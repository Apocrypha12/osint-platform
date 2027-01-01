import React, { useEffect, useState } from 'react'
import InstagramLogin from '../components/InstagramLogin'
import TargetPicker from '../components/TargetPicker'
import { creditErrorText, useTargets, useUser } from './featureHooks'

export default function SentimentPage() {
  const { targets, targetId, select } = useTargets()
  const [userId] = useUser()
  const [summary, setSummary] = useState(null)
  const [commenters, setCommenters] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [collecting, setCollecting] = useState(false)
  const [progress, setProgress] = useState(null)
  const [collected, setCollected] = useState(null)

  const load = async (isCurrent = () => true) => {
    if (!targetId) return
    setLoading(true)
    setError(null)
    try {
      const [s, c] = await Promise.all([
        window.api.sentiment.summary(targetId),
        window.api.sentiment.topCommenters(targetId, 10),
      ])
      if (!isCurrent()) return
      setSummary(s)
      setCommenters(c || [])
    } catch (e) {
      setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let current = true
    load(() => current)
    return () => { current = false }
  }, [targetId])

  useEffect(() => window.api.onCommentsProgress(setProgress), [])
  useEffect(() => () => { window.api.stopInstagramJob() }, [])

  const collect = async () => {
    setCollecting(true)
    setProgress(null)
    setCollected(null)
    const result = await window.api.collectComments(targetId)
    setCollected(result)
    setCollecting(false)
    await load()
  }

  const analyze = async () => {
    setLoading(true)
    setError(null)
    try {
      await window.api.sentiment.analyze(targetId, 500, userId)
      window.dispatchEvent(new CustomEvent('credits:updated'))
      await load()
    } catch (e) {
      setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  const pos = summary?.positive?.count ?? 0
  const neg = summary?.negative?.count ?? 0
  const neu = summary?.neutral?.count ?? 0
  const total = pos + neg + neu || 1

  return (
    <div className="feature-panel p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Comment Sentiment</h1>
        <button onClick={analyze} disabled={loading || !targetId}
          className="px-4 py-2 rounded bg-indigo-600 text-white disabled:opacity-50 hover:bg-indigo-700">
          {loading ? 'Working…' : '📊 Analyze Comments (2 credits)'}
        </button>
      </div>

      <div className="mb-6">
        <TargetPicker targets={targets} targetId={targetId} onSelect={select} disabled={loading || collecting} />
      </div>

      <div className="mb-6">
        {collecting ? (
          <button onClick={() => window.api.stopInstagramJob()} className="px-4 py-2 rounded bg-red-600 text-white">Stop collecting</button>
        ) : (
          <button onClick={collect} disabled={loading || !targetId}
            className="px-4 py-2 rounded bg-gray-100 text-gray-700 hover:bg-gray-200 disabled:opacity-50">
            Collect comments from saved posts
          </button>
        )}
        {collecting && (
          <p className="text-sm text-gray-600 mt-2" role="status">
            {progress ? `Post ${progress.done + 1} of ${progress.total}, ${progress.saved} new comments. ` : 'Starting… '}
            Leaving this page stops it; what is saved stays.
          </p>
        )}
        {collected && <p className="text-sm text-gray-600 mt-2" role="status">{collected.output}</p>}
        <InstagramLogin needed={collected?.loginNeeded} />
      </div>

      {error && <div className="mb-4 p-3 bg-red-100 border border-red-300 rounded text-red-700 text-sm">{error}</div>}

      <div className="grid grid-cols-3 gap-4 mb-8">
        {[
          { label: 'Positive', val: pos, color: 'text-green-600', bg: 'bg-green-50' },
          { label: 'Neutral', val: neu, color: 'text-gray-600', bg: 'bg-gray-50' },
          { label: 'Negative', val: neg, color: 'text-red-600', bg: 'bg-red-50' },
        ].map(({ label, val, color, bg }) => (
          <div key={label} className={`${bg} border rounded-lg p-4`}>
            <div className="text-sm text-gray-600">{label}</div>
            <div className={`text-3xl font-bold ${color}`}>{val}</div>
            <div className="text-xs text-gray-500 mt-1">{Math.round((val / total) * 100)}% of total</div>
          </div>
        ))}
      </div>

      <div className="border rounded-lg">
        <h2 className="font-semibold p-4 bg-gray-50 border-b">Top Commenters</h2>
        {commenters.length > 0 ? (
          <table className="w-full text-sm">
            <thead><tr className="border-b text-left">
              <th className="p-3">Username</th>
              <th className="p-3">Comments</th>
              <th className="p-3">Total Likes</th>
            </tr></thead>
            <tbody>
              {commenters.map((c, i) => (
                <tr key={i} className={i < commenters.length - 1 ? 'border-b' : ''}>
                  <td className="p-3">@{c.username}</td>
                  <td className="p-3 font-semibold">{c.comment_count}</td>
                  <td className="p-3">{c.total_likes_received ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="p-8 text-center text-gray-500">No comments saved yet. Collect them above, then click &quot;Analyze Comments&quot;.</div>
        )}
      </div>
    </div>
  )
}
