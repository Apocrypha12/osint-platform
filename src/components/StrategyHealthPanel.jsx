import React, { useEffect, useState } from 'react'

function Sparkline({ points, width = 80, height = 20 }) {
  if (!points || points.length < 2) return <span className="text-gray-300">—</span>
  const max = Math.max(...points.map(p => p.pct), 1)
  const step = width / (points.length - 1)
  const d = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${i * step} ${height - (p.pct / max) * height}`)
    .join(' ')
  const first = points[0].pct
  const last = points[points.length - 1].pct
  const stroke = last >= first ? '#58c322' : '#ff6b6b'
  return (
    <svg width={width} height={height} className="overflow-visible">
      <path d={d} fill="none" stroke={stroke} strokeWidth="1.5" />
    </svg>
  )
}

export default function StrategyHealthPanel() {
  const [rows, setRows] = useState([])
  const [state, setState] = useState({})
  const [trends, setTrends] = useState({})
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const [health, st, tr, al] = await Promise.all([
        window.api.bypass.health(),
        window.api.bypass.state(),
        window.api.bypass.trends(30),
        window.api.bypass.alerts(),
      ])
      setRows(health)
      setState(Object.fromEntries(st.map(s => [s.strategy, s])))
      setTrends(tr)
      setAlerts(al)
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const reenable = async (strategy) => {
    await window.api.bypass.reenable(strategy)
    await load()
  }

  const color = (pct) => {
    if (pct >= 50) return 'text-emerald-700 bg-emerald-50'
    if (pct >= 10) return 'text-amber-700 bg-amber-50'
    return 'text-red-700 bg-red-50'
  }

  return (
    <div className="border rounded p-4" style={{ background: '#121212', color: '#f5f5f5', borderColor: '#262626' }}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-medium">Bypass strategy health</h3>
        <button onClick={load} className="ig-btn">
          {loading ? '…' : 'Refresh'}
        </button>
      </div>

      {alerts.length > 0 && (
        <div className="mb-3 p-2.5 rounded bg-red-50 border border-red-200 text-red-800 text-sm">
          <div className="font-medium mb-1">Success rate dropped this week</div>
          {alerts.map(a => (
            <div key={a.strategy} className="text-xs">
              <span className="font-mono">{a.strategy}</span>: {a.last_week}% → {a.this_week}%
              <span className="ml-1 opacity-70">(−{a.drop} pts)</span>
            </div>
          ))}
        </div>
      )}

      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-gray-500">
            <th className="p-1.5">Strategy</th>
            <th className="p-1.5">Wins</th>
            <th className="p-1.5">Attempts</th>
            <th className="p-1.5">Success</th>
            <th className="p-1.5">Trend</th>
            <th className="p-1.5">State</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(r => {
            const s = state[r.strategy]
            const disabled = s && s.enabled === 0
            return (
              <tr key={r.strategy} className={`border-t ${disabled ? 'opacity-60' : ''}`}>
                <td className="p-1.5 font-mono text-xs">{r.strategy}</td>
                <td className="p-1.5">{r.wins}</td>
                <td className="p-1.5">{r.attempts}</td>
                <td className="p-1.5">
                  <span className={`px-2 py-0.5 rounded text-xs ${color(r.pct)}`}>
                    {r.pct}%
                  </span>
                </td>
                <td className="p-1.5">
                  <Sparkline points={trends[r.strategy]} />
                </td>
                <td className="p-1.5">
                  {disabled ? (
                    <button
                      onClick={() => reenable(r.strategy)}
                      title={s.reason}
                      className="px-2 py-0.5 rounded text-xs bg-gray-100 hover:bg-gray-200"
                    >
                      Re-enable
                    </button>
                  ) : (
                    <span className="px-2 py-0.5 rounded text-xs bg-emerald-50 text-emerald-700">
                      active
                    </span>
                  )}
                </td>
              </tr>
            )
          })}
          {!rows.length && (
            <tr><td colSpan={6} className="p-3 text-center text-gray-400">No attempts logged yet.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
