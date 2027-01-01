import React, { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'

export default function CreditBadge({ userId }) {
  const [balance, setBalance] = useState(null)
  const nav = useNavigate()

  const refresh = useCallback(async () => {
    if (!userId) return
    try {
      setBalance(await window.api.credits.balance(userId))
    } catch (e) {
      console.warn('[CreditBadge] refresh failed:', e.message)
    }
  }, [userId])

  useEffect(() => {
    refresh()
    const onUpdate = () => refresh()
    const onFocus = () => refresh()
    window.addEventListener('credits:updated', onUpdate)
    window.addEventListener('focus', onFocus)
    const t = setInterval(refresh, 30000)
    return () => {
      window.removeEventListener('credits:updated', onUpdate)
      window.removeEventListener('focus', onFocus)
      clearInterval(t)
    }
  }, [refresh])

  if (!userId) return null

  return (
    <button
      onClick={() => nav('/credits')}
      title="View credits and purchase"
      className="border-0 cursor-pointer flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-indigo-50 text-indigo-700 text-sm font-medium hover:bg-indigo-100 transition-colors"
    >
      <span className="font-semibold">{balance ?? '—'}</span>
      <span className="text-xs opacity-70">credits</span>
    </button>
  )
}
