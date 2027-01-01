import React, { useEffect, useState } from 'react'
import InstagramLogin from '../components/InstagramLogin'
import { errorText } from './featureHooks'

export default function FollowsPage() {
  const [targets, setTargets] = useState([])
  const [targetId, setTargetId] = useState(null)
  const [events, setEvents] = useState([])
  const [pairs, setPairs] = useState([])
  const [checks, setChecks] = useState([])
  const [checking, setChecking] = useState(false)
  const [progress, setProgress] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const load = async (isCurrent = () => true) => {
    try {
      const [t, e, p, c] = await Promise.all([
        window.api.getTargets(),
        window.api.getFollowEvents(targetId),
        window.api.getTargetFollows(),
        window.api.getFollowChecks(),
      ])
      if (!isCurrent()) return
      setTargets(t.filter((x) => x.platform === 'instagram'))
      setEvents(e)
      setPairs(p)
      setChecks(c)
    } catch (err) {
      setError(errorText(err))
    }
  }

  useEffect(() => {
    let current = true
    load(() => current)
    return () => { current = false }
  }, [targetId])
  useEffect(() => window.api.onFollowsProgress(setProgress), [])
  useEffect(() => () => { window.api.stopInstagramJob() }, [])

  const check = async () => {
    setChecking(true)
    setProgress(null)
    setResult(null)
    setError(null)
    try {
      setResult(await window.api.checkFollows(targetId))
    } catch (err) {
      setError(errorText(err))
    }
    setChecking(false)
    await load()
  }

  const isMutual = (p) => pairs.some((x) => x.follower === p.followed && x.followed === p.follower)
  const shownPairs = pairs.filter((p) => !isMutual(p) || p.follower < p.followed)

  return (
    <div className="feature-panel p-6">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-2xl font-bold">Follows</h1>
        {checking ? (
          <button onClick={() => window.api.stopInstagramJob()} className="px-4 py-2 rounded bg-red-600 text-white">Stop</button>
        ) : (
          <button onClick={check} disabled={!targets.length}
            className="px-4 py-2 rounded bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50">
            Check follows now
          </button>
        )}
      </div>

      <label className="block mb-4">
        Account
        <select value={targetId ?? ''} disabled={checking} onChange={(e) => setTargetId(Number(e.target.value) || null)}>
          <option value="">All targets</option>
          {targets.map((t) => <option key={t.id} value={t.id}>{t.username}</option>)}
        </select>
      </label>

      <p className="text-sm text-gray-600 mb-4">
        The first check saves the lists as a starting point. Later checks record what changed since. Someone counts as
        unfollowed after missing from two checks in a row; deactivated accounts look the same.
      </p>

      {checking && (
        <p className="text-sm text-gray-600 mb-4" role="status">
          {progress
            ? `${progress.username} (${progress.number} of ${progress.total}): ${progress.count} of ${progress.expected} ${progress.direction}. `
            : 'Starting… '}
          Leaving this page stops it; finished lists stay saved.
        </p>
      )}
      {error && <p className="text-sm text-red-700 mb-4" role="alert">{error}</p>}
      {result && <p className="text-sm whitespace-pre-wrap mb-4" role="status">{result.output}</p>}
      <InstagramLogin needed={result?.loginNeeded} />

      <h2 className="text-lg font-semibold mt-6 mb-2">Between your targets</h2>
      {shownPairs.length ? (
        <ul className="text-sm">
          {shownPairs.map((p) => (
            <li key={`${p.follower} ${p.followed}`} className="py-1">
              {isMutual(p) ? `${p.follower} and ${p.followed} follow each other` : `${p.follower} follows ${p.followed}`}
            </li>
          ))}
        </ul>
      ) : <p className="text-sm text-gray-500">None found yet.</p>}

      <h2 className="text-lg font-semibold mt-6 mb-2">Changes</h2>
      {events.length ? (
        <table className="w-full text-sm">
          <tbody>
            {events.map((e) => (
              <tr key={e.id} className="border-b">
                <td className={`py-2 ${e.event === 'follow' ? 'text-green-700' : 'text-red-700'}`}>
                  {e.sentence}{e.other_id && <strong> (both are your targets)</strong>}
                </td>
                <td className="py-2 text-right text-gray-500">noticed {new Date(e.detected_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="text-sm text-gray-500">No changes recorded yet.</p>}

      <h2 className="text-lg font-semibold mt-6 mb-2">Last checks</h2>
      {checks.length ? (
        <ul className="text-sm">
          {checks.map((c) => (
            <li key={`${c.username} ${c.direction}`} className="py-1">
              {c.username}, {c.direction}: {c.count} {c.complete ? 'saved' : 'received, too few to compare'}, {new Date(c.checked_at).toLocaleString()}
            </li>
          ))}
        </ul>
      ) : <p className="text-sm text-gray-500">Nothing checked yet.</p>}
    </div>
  )
}
