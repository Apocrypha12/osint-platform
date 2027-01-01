// Longer follower lists take too many requests. The list of followed accounts has no such limit.
const MAX_FOLLOWERS = 5000
const PAGE_SIZE = 50
// Instagram leaves out a few accounts, such as deactivated ones. Far fewer means a broken list.
const COMPLETE_SHARE = 0.95

const pause = () => new Promise((resolve) => setTimeout(resolve, 2500 + Math.random() * 1500))

class Stopped extends Error {}

async function fetchUser(instagram, target) {
  let id = target.user_id
  if (!id) {
    const found = await instagram.getJson(`users/web_profile_info/?username=${encodeURIComponent(target.username)}`)
    id = found.data.user.id
  }
  const { user } = await instagram.getJson(`users/${id}/info/`)
  return { id: String(id), followers: user.follower_count, following: user.following_count, isPrivate: user.is_private }
}

async function fetchList(instagram, userId, direction, { wait, isStopped, onCount }) {
  const users = new Map()
  const cursors = new Set()
  let cursor = null
  do {
    if (isStopped()) throw new Stopped()
    const query = new URLSearchParams({ count: String(PAGE_SIZE) })
    if (direction === 'followers') query.set('search_surface', 'follow_list_page')
    if (cursor) query.set('max_id', cursor)
    const data = await instagram.getJson(`friendships/${userId}/${direction}/?${query}`)
    for (const u of data.users) users.set(String(u.pk), { user_id: String(u.pk), username: u.username })
    onCount(users.size)
    cursor = data.next_max_id ? String(data.next_max_id) : null
    if (cursors.has(cursor)) throw new Error('Instagram repeated a page of the list.')
    if (cursor) cursors.add(cursor)
    await wait()
  } while (cursor)
  return [...users.values()]
}

// Compares a complete list with the stored one. The first list is only the starting point.
// An account has to be missing twice in a row, because Instagram sometimes skips one.
async function saveList(db, target, direction, users, now) {
  const key = [target.id, direction]
  const isFirst = !(await db.get('SELECT 1 FROM follow_checks WHERE target_id = ? AND direction = ? AND complete = 1', key))
  const stored = await db.all('SELECT * FROM follow_members WHERE target_id = ? AND direction = ?', key)
  const known = new Map(stored.map((m) => [m.user_id, m]))
  const current = new Set(users.map((u) => u.user_id))
  const changes = { follow: 0, unfollow: 0, missing: 0 }

  const addEvent = (user, event, time) => {
    changes[event] += 1
    return db.run(
      `INSERT INTO follow_events (target_id, platform, user_id, username, event, direction, detected_at, url)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
      [target.id, target.platform, user.user_id, user.username, event, direction, time, `https://www.instagram.com/${user.username}/`]
    )
  }

  await db.exec('BEGIN')
  try {
    for (const user of users) {
      const member = known.get(user.user_id)
      if (!member) {
        await db.run(
          'INSERT INTO follow_members (target_id, direction, user_id, username, first_seen_at) VALUES (?, ?, ?, ?, ?)',
          [...key, user.user_id, user.username, now]
        )
        if (!isFirst) await addEvent(user, 'follow', now)
      } else if (member.missing_since || member.username !== user.username) {
        await db.run(
          'UPDATE follow_members SET username = ?, missing_since = NULL WHERE target_id = ? AND direction = ? AND user_id = ?',
          [user.username, ...key, user.user_id]
        )
      }
    }
    for (const member of stored.filter((m) => !current.has(m.user_id))) {
      const memberKey = [...key, member.user_id]
      if (member.missing_since) {
        await addEvent(member, 'unfollow', member.missing_since)
        await db.run('DELETE FROM follow_members WHERE target_id = ? AND direction = ? AND user_id = ?', memberKey)
      } else {
        changes.missing += 1
        await db.run('UPDATE follow_members SET missing_since = ? WHERE target_id = ? AND direction = ? AND user_id = ?', [now, ...memberKey])
      }
    }
    await db.run('INSERT INTO follow_checks (target_id, direction, complete, count, checked_at) VALUES (?, ?, 1, ?, ?)', [...key, users.length, now])
    await db.exec('COMMIT')
  } catch (err) {
    await db.exec('ROLLBACK')
    throw err
  }
  return { ...changes, isFirst, count: users.length }
}

function describe(direction, result) {
  const name = direction === 'followers' ? 'followers' : 'following'
  if (result.isFirst) return `${name}: ${result.count} saved as the starting point`
  const missing = result.missing ? `, ${result.missing} missing (confirmed at the next check)` : ''
  return `${name}: ${result.follow} new, ${result.unfollow} gone${missing}`
}

async function checkTarget({ instagram, db, target, wait, isStopped, onCount }) {
  const user = await fetchUser(instagram, target)
  await db.run('UPDATE targets SET user_id = ? WHERE id = ?', [user.id, target.id])
  await wait()
  if (user.isPrivate) {
    const { following } = await instagram.getJson(`friendships/show/${user.id}/`)
    await wait()
    if (!following) return ['skipped, the account is private and your login does not follow it']
  }
  const notes = []
  for (const direction of ['following', 'followers']) {
    const expected = user[direction]
    if (direction === 'followers' && expected > MAX_FOLLOWERS) {
      notes.push(`followers: skipped, ${expected.toLocaleString('en-US')} is over the limit of ${MAX_FOLLOWERS.toLocaleString('en-US')}`)
      continue
    }
    const users = await fetchList(instagram, user.id, direction, {
      wait, isStopped, onCount: (count) => onCount({ direction, count, expected }),
    })
    const now = new Date().toISOString()
    if (users.length < expected * COMPLETE_SHARE - 1) {
      await db.run('INSERT INTO follow_checks (target_id, direction, complete, count, checked_at) VALUES (?, ?, 0, ?, ?)', [target.id, direction, users.length, now])
      notes.push(`${direction}: not compared, Instagram sent only ${users.length} of ${expected}`)
    } else {
      notes.push(describe(direction, await saveList(db, target, direction, users, now)))
    }
  }
  return notes
}

// The first refusal ends the whole run, so it is not repeated for the next account.
async function checkFollows({ instagram, db, targets, onProgress, isStopped, wait = pause }) {
  const lines = []
  for (const [index, target] of targets.entries()) {
    try {
      const notes = await checkTarget({
        instagram, db, target, wait, isStopped,
        onCount: (now) => onProgress({ ...now, username: target.username, number: index + 1, total: targets.length }),
      })
      lines.push(`${target.username}: ${notes.join('; ')}`)
    } catch (err) {
      if (err instanceof Stopped) return [...lines, 'Stopped. Finished lists are saved.']
      err.message = [...lines, `${target.username}: ${err.message}`].join('\n')
      throw err
    }
  }
  return lines
}

module.exports = { checkFollows }
