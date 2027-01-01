import React, { useEffect, useState } from 'react'
import { creditErrorText, creditsChanged, useUser } from './featureHooks'

export default function CreditsPage() {
  const [userId, setUserId] = useUser()
  const [email, setEmail] = useState('')
  const [error, setError] = useState(null)
  const [balance, setBalance] = useState(null)
  const [packages, setPackages] = useState([])
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!userId) return undefined
    refresh()
    window.addEventListener('credits:updated', refresh)
    return () => window.removeEventListener('credits:updated', refresh)
  }, [userId])

  const refresh = async () => {
    setLoading(true)
    setError(null)
    try {
      const [b, p, h] = await Promise.all([
        window.api.credits.balance(userId),
        window.api.credits.packages(),
        window.api.credits.history(userId, 20),
      ])
      setBalance(b)
      setPackages(Object.entries(p || {}).map(([id, data]) => ({ id, ...data })))
      setHistory(h || [])
    } catch (e) {
      if (creditErrorText(e).startsWith('Please sign in')) setUserId(null)
      else setError(creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  const buy = async (pkg) => {
    setLoading(true)
    setError(null)
    try {
      await window.api.credits.purchase(userId, pkg.id)
    } catch (e) {
      setError('Purchase failed: ' + creditErrorText(e))
    } finally {
      setLoading(false)
    }
  }

  const signIn = async (event) => {
    event.preventDefault()
    setError(null)
    try {
      setUserId((await window.api.credits.signIn(email)).id)
      creditsChanged()
    } catch (e) {
      setError(creditErrorText(e))
    }
  }

  const errorBox = error && <div className="mb-4 p-3 bg-red-100 border border-red-300 rounded text-red-700 text-sm" role="alert">{error}</div>

  if (!userId) {
    return (
      <form className="feature-panel p-6 max-w-4xl" onSubmit={signIn}>
        <h1 className="text-2xl font-bold mb-2">Sign in to manage credits</h1>
        <p className="text-sm text-gray-600 mb-4">New users start with 100 free credits. The account exists only on this computer.</p>
        {errorBox}
        <div className="flex gap-2">
          <input type="email" required aria-label="Email" placeholder="you@example.com" value={email}
            onChange={(e) => setEmail(e.target.value)} className="flex-1 border rounded px-3 py-2 bg-gray-50" />
          <button type="submit" className="px-4 py-2 rounded bg-indigo-600 text-white hover:bg-indigo-700">Sign in</button>
        </div>
      </form>
    )
  }

  return (
    <div className="feature-panel p-6 max-w-4xl">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Credits</h1>
        <button onClick={() => setUserId(null)} className="px-3 py-1.5 rounded bg-gray-100 text-sm text-gray-700 hover:bg-gray-200">Sign out</button>
      </div>
      {errorBox}

      <div className="bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-lg p-8 mb-8">
        <div className="text-sm opacity-90">Current Balance</div>
        <div className="text-5xl font-bold">{balance ?? '—'}</div>
        <div className="text-sm mt-2 opacity-75">Credits available for premium features</div>
      </div>

      <h2 className="text-lg font-semibold mb-4">Buy Credits</h2>
      <div className="grid grid-cols-3 gap-4 mb-8">
        {packages.map(p => (
          <div key={p.id} className="border rounded-lg p-6 flex flex-col hover:shadow-lg transition">
            <div className="font-semibold text-lg capitalize">{p.id}</div>
            <div className="text-3xl font-bold text-indigo-600 my-3">{p.credits}</div>
            <div className="text-sm text-gray-600 mb-4">credits</div>
            <div className="text-2xl font-semibold mb-4">${p.price.toFixed(2)}</div>
            <button onClick={() => buy(p)} disabled={loading}
              className="mt-auto px-4 py-2 rounded bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50">
              Purchase
            </button>
          </div>
        ))}
      </div>

      <h2 className="text-lg font-semibold mb-4">Recent Activity</h2>
      {history.length > 0 ? (
        <table className="w-full text-sm border rounded">
          <thead><tr className="bg-gray-50 text-left border-b">
            <th className="p-3">Date</th>
            <th className="p-3">Action</th>
            <th className="p-3 text-right">Amount</th>
          </tr></thead>
          <tbody>
            {history.map((t, i) => (
              <tr key={i} className={i < history.length - 1 ? 'border-b' : ''}>
                <td className="p-3 text-gray-600">{new Date(t.created_at).toLocaleDateString()}</td>
                <td className="p-3 capitalize">{t.action.replace(/[_:]/g, ' ')}</td>
                <td className={`p-3 text-right font-semibold ${t.credits_used < 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {t.credits_used > 0 ? '-' : '+'}{Math.abs(t.credits_used)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="text-center py-8 bg-gray-50 rounded border">
          <div className="text-gray-500">No transactions yet</div>
        </div>
      )}
    </div>
  )
}
