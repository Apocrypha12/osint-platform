const { execFile, spawn } = require('child_process')
const fs = require('fs')
const path = require('path')
const readline = require('readline')

// Mister Download Manager is a separate program. This only runs its command-line tool.
const CLI = path.join(process.env.ProgramFiles || 'C:\\Program Files', 'Mister Download Manager', 'misterdownloadmanager-cli.exe')
const MAX_JOBS = 50

const isInstalled = () => fs.existsSync(CLI)

function parseLine(line) {
  try {
    return JSON.parse(line)
  } catch {
    return null
  }
}

function runCli(args, timeout = 20000) {
  return new Promise((resolve, reject) => {
    execFile(CLI, args, { windowsHide: true, timeout, maxBuffer: 50 * 1024 * 1024 }, (err, stdout, stderr) => {
      const answer = parseLine(stdout.trim().split('\n').pop())
      if (answer?.error || err) {
        const failure = new Error(answer?.error || stderr.trim() || err.message)
        failure.code = answer?.code
        reject(failure)
      } else resolve(answer)
    })
  })
}

const addToMdm = ({ url, name }, folder) =>
  runCli(['add', '--json', '--silent', '--output', folder, ...(name ? ['--name', name] : []), url])

// Hands the files to Mister Download Manager, or saves them here if it does not take the first one.
async function deliver({ files, folder, getFile, add = addToMdm, hasMdm = isInstalled }) {
  fs.mkdirSync(folder, { recursive: true })
  let sent = 0
  if (hasMdm()) {
    try {
      for (const file of files) {
        await add(file, folder)
        sent += 1
      }
      return `Sent ${sent} file(s) to Mister Download Manager, saving to ${folder}`
    } catch (err) {
      if (sent) throw new Error(`Mister Download Manager took only ${sent} of ${files.length} files: ${err.message}`)
      console.error('[mdm] not used:', err.message)
    }
  }
  for (const file of files) fs.writeFileSync(path.join(folder, file.name), await getFile(file.url))
  return `Saved ${files.length} file(s) to ${folder}`
}

const QUALITIES = {
  best: { video: [], playlist: [] },
  1080: { video: ['--quality', '1080'], playlist: ['--format', 'bv*[height<=1080]+ba/b[height<=1080]'] },
  720: { video: ['--quality', '720'], playlist: ['--format', 'bv*[height<=720]+ba/b[height<=720]'] },
  480: { video: ['--quality', '480'], playlist: ['--format', 'bv*[height<=480]+ba/b[height<=480]'] },
  mp3: { video: ['--format', 'mp3:320'], playlist: ['--format', 'mp3:320'] },
}

function jobArgs(kind, url, quality) {
  if (kind === 'gallery') return ['gallery-get', '--json', url]
  const choice = QUALITIES[quality]?.[kind]
  if (!choice) throw new Error('Unknown kind or quality.')
  return [`${kind}-get`, '--json', ...choice, url]
}

// Updates a job from one line that the command-line tool printed.
function applyEvent(job, event) {
  if (event.error && !event.event) job.message = event.error
  else if (event.event === 'progress') Object.assign(job, { downloaded: event.downloaded, size: event.size, speed: event.speed })
  else if (event.event === 'done') job.message = event.path
  else if (event.event === 'finished') {
    const failed = event.failed?.length || 0
    job.message = `${event.saved} saved, ${event.skipped} already there${failed ? `, ${failed} failed: ${event.failed[0].error}` : ''}`
  } else if (event.title) job.title = event.title
}

function createDownloads({ folder }) {
  const jobs = []
  const children = new Map()
  let lastId = 0

  return {
    async start({ kind, url: input, quality = 'best' }) {
      if (!isInstalled()) throw new Error('Mister Download Manager is not installed.')
      const url = String(input).trim()
      const allowed = kind === 'file' ? /^(https?:\/\/|ftps?:\/\/|magnet:\?)\S+$/i : /^https?:\/\/\S+$/i
      if (!allowed.test(url)) throw new Error('Enter a full address, for example https://example.com/file.zip')
      fs.mkdirSync(folder(), { recursive: true })
      if (kind === 'file') {
        await addToMdm({ url }, folder())
        return
      }
      const child = spawn(CLI, jobArgs(kind, url, quality), { cwd: folder(), windowsHide: true })
      const job = { id: ++lastId, kind, url, state: 'running', title: null, message: null, downloaded: 0, size: null, speed: 0 }
      jobs.unshift(job)
      jobs.splice(MAX_JOBS)
      children.set(job.id, child)
      readline.createInterface({ input: child.stdout }).on('line', (line) => {
        const event = parseLine(line)
        if (event) applyEvent(job, event)
      })
      let errors = ''
      child.stderr.on('data', (d) => (errors = (errors + d).slice(-1000)))
      child.on('error', (err) => {
        children.delete(job.id)
        Object.assign(job, { state: 'failed', message: err.message, speed: 0 })
      })
      child.on('close', (code) => {
        children.delete(job.id)
        job.speed = 0
        if (job.state === 'running') job.state = code === 0 ? 'done' : 'failed'
        if (job.state === 'failed') job.message = job.message || errors.trim() || `Stopped with code ${code}`
      })
    },

    jobs: () => jobs,

    // The tool runs yt-dlp and ffmpeg below it, so the whole tree has to end.
    stop(id) {
      const child = children.get(id)
      if (!child) return
      jobs.find((j) => j.id === id).state = 'stopped'
      execFile('taskkill', ['/PID', String(child.pid), '/T', '/F'], () => {})
    },

    stopAll() {
      for (const id of [...children.keys()]) this.stop(id)
    },

    async list() {
      if (!isInstalled()) return { state: 'missing' }
      try {
        const { downloads, queues } = await runCli(['status', '--json'])
        return { state: 'on', downloads, queues: queues || [] }
      } catch (err) {
        return { state: err.code === 'api-off' ? 'off' : 'error', error: err.message }
      }
    },

    async control(action, ids) {
      if (!['pause', 'start', 'remove'].includes(action) || !ids.every(Number.isInteger)) throw new Error('Unknown action.')
      await runCli([action, '--json', ...ids.map(String)])
    },

    async queue(action, name) {
      if (!['start-queue', 'stop-queue'].includes(action)) throw new Error('Unknown action.')
      await runCli([action, '--json', '--', String(name)])
    },

    turnOnApi: () => runCli(['api', '--json', 'on']),
    installGallery: () => runCli(['install-gallery-dl', '--json'], 300000),
  }
}

module.exports = { applyEvent, createDownloads, deliver }
