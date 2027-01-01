import React, { useEffect, useState } from 'react'
import TargetPicker from '../components/TargetPicker'
import LiveView from './LiveView'
import { errorText, useTargets } from './featureHooks'

const TOOL_DESCRIPTIONS = {
  story: { title: '📖 Story Viewer', desc: 'View Instagram stories. Instagram shows stories only after you log in below.' },
  post: { title: '📸 Post Viewer', desc: 'View and download the newest posts of a public Instagram account' },
  hashtag: { title: '#️⃣ Hashtag Generator', desc: 'Generate relevant hashtags by category' },
  shadowban: { title: '⚠️ Shadowban Checker', desc: 'Estimate the shadowban risk of an account from its likes' },
}

function SeoPages() {
  const { targets, targetId, select } = useTargets()
  const [pages, setPages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    window.api.seo.list().then(setPages, (e) => setError(errorText(e)))
  }, [])

  const generate = async () => {
    setLoading(true)
    setError(null)
    try {
      await window.api.seo.generate(targetId)
      setPages(await window.api.seo.list())
    } catch (e) {
      setError(errorText(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-8">
      <h2 className="text-xl font-bold mb-2">SEO Pages</h2>
      <p className="text-sm text-gray-600 mb-4">Prepares pages on this computer. Nothing goes online until you export them with &quot;npm run seo:export&quot; and upload them yourself.</p>
      <div className="flex gap-4 items-end mb-4">
        <TargetPicker targets={targets} targetId={targetId} onSelect={select} disabled={loading} />
        <button onClick={generate} disabled={loading || !targetId}
          className="px-4 py-2 rounded bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50">
          {loading ? 'Generating…' : 'Generate pages'}
        </button>
      </div>
      {error && <p className="mb-4 text-sm text-red-700" role="alert">{error}</p>}
      <ul className="text-sm">
        {pages.map((p) => <li key={p.slug} className="mb-2"><strong>{p.slug}</strong><br />{p.description}</li>)}
      </ul>
    </section>
  )
}

function Posts({ posts, onDownload, busy }) {
  if (!posts.length) return <p className="text-sm">This account has no posts.</p>
  return posts.map((p) => (
    <div key={p.shortcode} className="border-b py-3 flex gap-4 items-start">
      {p.picture && <img src={p.picture} alt={p.caption || 'Post'} className="w-40 rounded" />}
      <div>
      <p className="text-sm mb-1">{p.caption || 'No caption'}</p>
      <p className="text-xs text-gray-500 mb-2">
        {new Date(p.taken_at).toLocaleDateString()}{p.likes > 3 && ` · ${p.likes} likes`} · {p.comments} comments
      </p>
      <button onClick={() => onDownload(p.shortcode)} disabled={busy}
        className="px-3 py-1 rounded bg-gray-100 text-sm hover:bg-gray-200 disabled:opacity-50">Download</button>
      </div>
    </div>
  ))
}

export default function ToolsPage() {
  const [tab, setTab] = useState('story')
  const [input, setInput] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [downloaded, setDownloaded] = useState(null)

  const download = async (start) => {
    setLoading(true)
    setDownloaded(null)
    setDownloaded(await start())
    setLoading(false)
  }
  const downloadPost = (code) => download(() => window.api.downloadPost(code))
  const downloadStory = (url) => download(() => window.api.downloadStory(url))

  const run = async () => {
    if (!input.trim()) return
    setLoading(true)
    setError(null)
    setResult(null)
    setDownloaded(null)

    try {
      let r
      if (tab === 'story') r = { story: input.trim().replace(/^@/, '') }
      else if (tab === 'post') r = await window.api.tools.postViewer(input.trim())
      else if (tab === 'hashtag') r = await window.api.tools.hashtags(input.trim())
      else if (tab === 'shadowban') r = await window.api.tools.shadowban(input.trim())
      setResult(r)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') run()
  }

  const tabs = Object.entries(TOOL_DESCRIPTIONS)

  return (
    <div className="feature-panel p-6 max-w-3xl">
      <h1 className="text-3xl font-bold mb-2">Free Tools</h1>
      <p className="text-gray-600 mb-6">No credits needed • 100% free</p>

      <div className="flex gap-2 mb-6 flex-wrap">
        {tabs.map(([k, { title }]) => (
          <button key={k} onClick={() => { setTab(k); setResult(null); setError(null); setDownloaded(null) }} disabled={loading}
            className={`px-4 py-2 rounded font-medium transition ${
              tab === k
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}>
            {title}
          </button>
        ))}
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
        <p className="text-sm text-blue-800">{TOOL_DESCRIPTIONS[tab].desc}</p>
      </div>

      <div className="mb-6">
        <label className="block text-sm font-medium mb-2">
          {tab === 'hashtag' ? 'Hashtag Category or Keyword' : 'Instagram Username'}
        </label>
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder={tab === 'hashtag' ? 'e.g., travel, fitness' : 'e.g., cristiano'}
            className="flex-1 border rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            onClick={run}
            disabled={loading || !input.trim()}
            className="px-6 py-3 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? '⏳ Loading…' : '🔍 Search'}
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          <strong>Error:</strong> {error}
        </div>
      )}

      {downloaded && (
        <div className="mb-4 text-sm" role="status">
          {downloaded.output}{' '}
          {downloaded.ok && <button onClick={() => window.api.openDownloads()} className="px-3 py-1 rounded bg-gray-100">Open folder</button>}
        </div>
      )}

      {result && (
        <div className="border rounded-lg p-6 bg-gray-50">
          <h3 className="font-semibold mb-4">Result</h3>
          {result.story && (
            <LiveView key={result.story} url={`https://www.instagram.com/stories/${encodeURIComponent(result.story)}/`}
              onDownloadPost={downloadPost} onDownloadStory={downloadStory} busy={loading} />
          )}
          {Array.isArray(result) && <Posts posts={result} onDownload={downloadPost} busy={loading} />}
          {result.hashtags && (
            <div className="flex flex-wrap gap-2">
              {result.hashtags.map((tag) => (
                <span key={tag} className="px-3 py-1 bg-indigo-100 text-indigo-700 rounded-full text-sm">{tag}</span>
              ))}
              <p className="text-sm text-gray-500 w-full">Categories: {result.categories.join(', ')}</p>
            </div>
          )}
          {result.risk && (
            <>
              <p className="text-2xl font-bold">{result.risk} risk</p>
              <p className="text-sm my-2">
                Typical likes went from {result.earlier_likes} to {result.recent_likes} ({result.change_percent}%).
              </p>
              <p className="text-sm text-gray-500">{result.note}</p>
            </>
          )}
        </div>
      )}

      {!result && !error && (
        <div className="text-center py-12 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
          <p className="text-gray-500 text-lg">Enter a query to get started</p>
          <p className="text-gray-400 text-sm mt-1">Results appear here</p>
        </div>
      )}

      <SeoPages />
    </div>
  )
}
