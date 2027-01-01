// Run with: node --test tests/follows.test.js
const assert = require('node:assert')
const fs = require('node:fs')
const path = require('node:path')
const test = require('node:test')
const sqlite3 = require('sqlite3')
const { checkFollows } = require('../electron/follows')

async function setup() {
  const raw = new sqlite3.Database(':memory:')
  const call = (method) => (sql, params = []) =>
    new Promise((resolve, reject) => raw[method](sql, params, function done(err, out) { err ? reject(err) : resolve(method === 'run' ? this : out) }))
  const db = { run: call('run'), get: call('get'), all: call('all'), exec: (sql) => call('run')(sql) }
  await new Promise((resolve, reject) => raw.exec(fs.readFileSync(path.join(__dirname, '../schema.sql'), 'utf8'), (e) => (e ? reject(e) : resolve())))
  await db.run("INSERT INTO targets (id, platform, username, user_id, added_at) VALUES (1, 'instagram', 'a', '10', 'x')")
  return db
}

// Serves lists in pages of 2. Counts can differ from the lists to imitate a broken reply.
const fake = (state) => ({
  async getJson(url) {
    if (url.includes('/info/')) {
      return { user: { pk: 10, follower_count: state.followerCount ?? state.followers.length, following_count: state.following.length, is_private: Boolean(state.private) } }
    }
    if (url.includes('/show/')) return { following: false }
    if (state.refuse) throw new Error('Instagram refused (429)')
    const [, direction, query] = url.match(/friendships\/10\/(\w+)\/\?(.*)/)
    const start = Number(new URLSearchParams(query).get('max_id') || 0)
    const names = state[direction]
    return {
      users: names.slice(start, start + 2).map((n) => ({ pk: `id_${n}`, username: n })),
      next_max_id: start + 2 < names.length ? start + 2 : undefined,
    }
  },
})

const check = async (db, state, options = {}) =>
  checkFollows({ instagram: fake(state), db, targets: await db.all('SELECT * FROM targets'), onProgress() {}, isStopped: () => false, wait: async () => {}, ...options })
const events = (db) => db.all('SELECT direction, event, username FROM follow_events ORDER BY id')

test('records changes in both directions', async () => {
  const db = await setup()
  await check(db, { followers: ['x', 'y', 'z'], following: ['m'] })
  assert.deepEqual(await events(db), [])
  await check(db, { followers: ['x', 'y', 'z', 'new'], following: ['m', 'n'] })
  assert.deepEqual((await events(db)).map((e) => `${e.direction} ${e.event} ${e.username}`), ['following follow n', 'followers follow new'])
  await check(db, { followers: ['x', 'y', 'new'], following: ['n'] })
  assert.equal((await events(db)).length, 2, 'missing once is not an unfollow')
  await check(db, { followers: ['x', 'y', 'new', 'z'], following: ['n'] })
  assert.deepEqual((await events(db)).slice(2).map((e) => `${e.direction} ${e.event} ${e.username}`), ['following unfollow m'])
})

test('does not compare incomplete, refused or stopped lists', async () => {
  const db = await setup()
  const many = Array.from({ length: 100 }, (_, i) => `u${i}`)
  await check(db, { followers: many, following: [] })
  const [line] = await check(db, { followers: many.slice(0, 50), followerCount: 100, following: [] })
  assert.match(line, /only 50 of 100/)
  await assert.rejects(check(db, { followers: [], following: ['x'], refuse: true }), /429/)
  assert.match((await check(db, { followers: [], following: [] }, { isStopped: () => true })).at(-1), /Stopped/)
  assert.deepEqual(await events(db), [])
  assert.equal((await db.get('SELECT COUNT(*) AS n FROM follow_members WHERE missing_since IS NOT NULL')).n, 0)
})

test('skips private accounts and very long follower lists', async () => {
  const db = await setup()
  assert.match((await check(db, { followers: [], following: [], private: true }))[0], /private/)
  assert.match((await check(db, { followers: [], followerCount: 90000, following: ['m'] }))[0], /1 saved.*90,000 is over/)
})
