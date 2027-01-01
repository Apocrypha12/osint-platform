import React, { useCallback, useEffect, useState } from 'react'
import { useTask } from './featureHooks'

const REFRESH_MS = 1500
const KINDS = [
  ['file', 'File or magnet link'],
  ['video', 'Video from a page'],
  ['playlist', 'Playlist or channel'],
  ['gallery', 'Image gallery'],
]
const QUALITIES = [['best', 'Best'], ['1080', '1080p'], ['720', '720p'], ['480', '480p'], ['mp3', 'Sound only (MP3)']]
const SMALL = 'px-3 py-1 rounded bg-gray-100 text-sm text-gray-700 hover:bg-gray-200 disabled:opacity-50'

function formatSize(bytes) {
  if (bytes == null) return '?'
  const unit = Math.min(3, Math.floor(Math.log(Math.max(bytes, 1)) / Math.log(1024)))
  return `${(bytes / 1024 ** unit).toFixed(unit ? 1 : 0)} ${['B', 'KB', 'MB', 'GB'][unit]}`
}

function Progress({ item }) {
  const percent = item.size ? Math.min(100, Math.round((item.downloaded / item.size) * 100)) : null
  return (
    <>
      {percent != null && (
        <div className="bg-gray-200 rounded h-2 my-1"><div className="bg-indigo-600 rounded h-2" style={{ width: `${percent}%` }} /></div>
      )}
      <p className="text-xs text-gray-500">
        {formatSize(item.downloaded)} of {formatSize(item.size)}{percent != null && ` (${percent}%)`}
        {item.speed > 0 && `, ${formatSize(item.speed)}/s`}
      </p>
    </>
  )
}

export default function DownloadsPage() {
  const [kind, setKind] = useState('file')
  const [quality, setQuality] = useState('best')
  const [url, setUrl] = useState('')
  const [jobs, setJobs] = useState([])
  const [mdm, setMdm] = useState(null)
  const { busy, error, run } = useTask()

  const load = useCallback(async () => {
    const [newJobs, list] = await Promise.all([window.api.downloads.jobs(), window.api.downloads.list()])
    setJobs(newJobs)
    setMdm(list)
  }, [])

  useEffect(() => {
    let timer
    let active = true
    const refresh = async () => {
      await load()
      if (active) timer = setTimeout(refresh, REFRESH_MS)
    }
    refresh()
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [load])

  const act = (task) => run(async () => {
    await task()
    await load()
  })

  const start = (event) => {
    event.preventDefault()
    act(async () => {
      await window.api.downloads.start({ kind, url, quality })
      setUrl('')
    })
  }

  return (
    <div className="feature-panel p-6">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-2xl font-bold">Downloads</h1>
        <button onClick={() => window.api.openDownloads()} className={SMALL}>Open folder</button>
      </div>

      {mdm?.state === 'missing' && (
        <p className="text-sm text-red-700 mb-4" role="alert">Mister Download Manager is not installed, so this page cannot download.</p>
      )}

      <form onSubmit={start} className="mb-4">
        <div className="flex gap-2 mb-2">
          <select aria-label="What to download" value={kind} onChange={(e) => setKind(e.target.value)} className="ml-0">
            {KINDS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          {(kind === 'video' || kind === 'playlist') && (
            <select aria-label="Quality" value={quality} onChange={(e) => setQuality(e.target.value)}>
              {QUALITIES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          )}
        </div>
        <div className="flex gap-2">
          <input type="text" aria-label="Address" placeholder="https://…" value={url} onChange={(e) => setUrl(e.target.value)} className="flex-1" />
          <button type="submit" disabled={busy || !url.trim()} className="px-4 py-2 rounded bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50">
            Download
          </button>
        </div>
      </form>
      {error && <p className="text-sm text-red-700 mb-4" role="alert">{error}</p>}

      <h2 className="text-lg font-semibold mt-6 mb-2">Videos, playlists and galleries</h2>
      {jobs.length ? jobs.map((job) => (
        <div key={job.id} className="border-b py-3 flex gap-4 justify-between items-start">
          <div className="flex-1" style={{ minWidth: 0, overflowWrap: 'anywhere' }}>
            <p className="text-sm font-medium">{job.title || job.url}</p>
            {job.state === 'running' && <Progress item={job} />}
            {job.state !== 'running' && (
              <p className={`text-xs ${job.state === 'failed' ? 'text-red-700' : 'text-gray-500'}`}>
                {{ done: 'Done', failed: 'Failed', stopped: 'Stopped' }[job.state]}{job.message && `: ${job.message}`}
              </p>
            )}
            {job.state === 'failed' && /gallery-dl is not installed/.test(job.message) && (
              <button className={`${SMALL} mt-2`} disabled={busy} onClick={() => act(() => window.api.downloads.installGallery())}>
                {busy ? 'Installing…' : 'Install gallery-dl'}
              </button>
            )}
          </div>
          {job.state === 'running' && <button className={SMALL} onClick={() => window.api.downloads.stop(job.id)}>Stop</button>}
        </div>
      )) : <p className="text-sm text-gray-500">None since the app was opened.</p>}

      <h2 className="text-lg font-semibold mt-6 mb-2">In Mister Download Manager</h2>
      {mdm?.state === 'off' && (
        <>
          <p className="text-sm text-gray-600 mb-2">
            Files go to its own window. To see and control them here, its automation API has to be on. That lets programs on
            this computer manage its downloads; you can turn it off again in its options.
          </p>
          <button className={SMALL} disabled={busy} onClick={() => act(() => window.api.downloads.turnOn())}>Turn on</button>
        </>
      )}
      {mdm?.state === 'error' && <p className="text-sm text-gray-600">{mdm.error}</p>}
      {mdm?.state === 'on' && (
        <>
          <div className="flex gap-2 flex-wrap mb-2">
            {mdm.queues.map((q) => (
              <button key={q.name} className={SMALL} disabled={busy}
                onClick={() => act(() => window.api.downloads.queue(q.running ? 'stop-queue' : 'start-queue', q.name))}>
                {q.running ? 'Stop' : 'Start'} {q.name}
              </button>
            ))}
          </div>
          {!mdm.downloads.length && <p className="text-sm text-gray-500">Its list is empty.</p>}
          {mdm.downloads.slice().sort((a, b) => b.id - a.id).slice(0, 100).map((d) => (
            <div key={d.id} className="border-b py-3 flex gap-4 justify-between items-start">
              <div className="flex-1" style={{ minWidth: 0, overflowWrap: 'anywhere' }}>
                <p className="text-sm font-medium">{d.file}</p>
                {d.status === 'Complete'
                  ? <p className="text-xs text-gray-500">Done, {formatSize(d.size)}</p>
                  : <><Progress item={d} /><p className="text-xs text-gray-500">{d.status}{d.error && `: ${d.error}`}</p></>}
              </div>
              <div className="flex gap-2">
                {d.status === 'Downloading' && <button className={SMALL} disabled={busy} onClick={() => act(() => window.api.downloads.control('pause', [d.id]))}>Pause</button>}
                {['Queued', 'Stopped', 'Error'].includes(d.status) && <button className={SMALL} disabled={busy} onClick={() => act(() => window.api.downloads.control('start', [d.id]))}>Start</button>}
                <button className={SMALL} disabled={busy} title="Takes it off the list and keeps the file" onClick={() => act(() => window.api.downloads.control('remove', [d.id]))}>Remove</button>
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  )
}
