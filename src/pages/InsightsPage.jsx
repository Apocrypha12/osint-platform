import React, { useEffect, useState } from 'react'
import TargetPicker from '../components/TargetPicker'
import { creditErrorText, useTargets, useUser } from './featureHooks'

const MODULES = [
  { key: 'mbti', label: 'MBTI Personality' },
  { key: 'persona', label: 'Persona Snapshot' },
  { key: 'lifestyle', label: 'Lifestyle Indicators' },
  { key: 'location', label: 'Location Inference' },
  { key: 'interests', label: 'Interests & Hobbies' },
  { key: 'patterns', label: 'Posting Patterns' },
  { key: 'engaged_accounts', label: 'Engaged Accounts' },
  { key: 'psychological_profile', label: 'Psychological Profile' },
  { key: 'spending_indicators', label: 'Income & Spending' },
]

export default function InsightsPage() {
  const { targets, targetId, select } = useTargets()
  const [userId] = useUser()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [active, setActive] = useState('mbti')
  const [error, setError] = useState(null)

  const load = async (isCurrent = () => true) => {
    if (!targetId) return
    setLoading(true)
    setError(null)
    try {
      const result = await window.api.insights.get(targetId)
      if (isCurrent()) setData(result)
    } catch (e) {
      setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let current = true
    setData(null)
    load(() => current)
    return () => { current = false }
  }, [targetId])

  const generate = async () => {
    setLoading(true)
    setError(null)
    try {
      await window.api.insights.generate(targetId, MODULES.map(m => m.key), userId)
      window.dispatchEvent(new CustomEvent('credits:updated'))
      await load()
    } catch (e) {
      setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  const refresh = async (mod) => {
    setLoading(true)
    setError(null)
    try {
      await window.api.insights.refresh(targetId, mod, userId)
      window.dispatchEvent(new CustomEvent('credits:updated'))
      await load()
    } catch (e) {
      setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="feature-panel p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">AI Insights</h1>
        <button onClick={generate} disabled={loading || !targetId}
          className="px-4 py-2 rounded bg-indigo-600 text-white disabled:opacity-50 hover:bg-indigo-700">
          {loading ? 'Working…' : '✨ Generate All (5 credits)'}
        </button>
      </div>

      <div className="mb-6">
        <TargetPicker targets={targets} targetId={targetId} onSelect={select} disabled={loading} />
      </div>

      {error && <div className="mb-4 p-3 bg-red-100 border border-red-300 rounded text-red-700 text-sm">{error}</div>}

      <div className="flex flex-wrap gap-2 mb-6">
        {MODULES.map(m => (
          <button key={m.key} onClick={() => setActive(m.key)}
            className={`px-3 py-1.5 rounded text-sm font-medium transition ${
              active === m.key
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}>
            {m.label}
          </button>
        ))}
      </div>

      {data && data[active] ? (
        <div className="border rounded-lg p-6 bg-gray-50">
          <div className="flex justify-between items-start mb-4">
            <h2 className="text-lg font-semibold">{MODULES.find(m => m.key === active)?.label}</h2>
            <button onClick={() => refresh(active)} disabled={loading}
              className="text-sm px-2 py-1 rounded bg-indigo-100 text-indigo-700 hover:bg-indigo-200 disabled:opacity-50">
              Refresh (5 credits)
            </button>
          </div>
          <pre className="whitespace-pre-wrap text-sm bg-gray-50 p-4 rounded border">
            {typeof data[active] === 'string' ? data[active] : JSON.stringify(data[active], null, 2)}
          </pre>
        </div>
      ) : (
        <div className="text-center py-12 bg-gray-50 rounded border-2 border-dashed border-gray-300">
          <p className="text-gray-500">No insights generated yet</p>
          <p className="text-sm text-gray-400 mt-1">Click &quot;Generate All&quot; to analyze this account</p>
        </div>
      )}
    </div>
  )
}
