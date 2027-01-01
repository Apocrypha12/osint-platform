const { spawn } = require('child_process')
const path = require('path')
const readline = require('readline')

const PY = process.env.OSINT_PYTHON || 'python'
const ROOT = path.join(__dirname, '..')
const DB_PATH = process.env.OSINT_DB || path.join(ROOT, 'osint.db')

let worker = null
let lastId = 0

// One Python process answers every request, because starting one takes seconds.
function startWorker() {
  const child = spawn(PY, [path.join(ROOT, 'py_worker.py'), DB_PATH], {
    cwd: ROOT,
    windowsHide: true,
    env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
  })
  const current = { child, waiting: new Map() }
  const end = (message) => {
    if (worker === current) worker = null
    for (const { reject } of current.waiting.values()) reject(new Error(message))
    current.waiting.clear()
  }
  child.on('error', (err) => end(`Python could not start: ${err.message}`))
  child.on('close', (code) => end(`Python stopped (${code}). Try again.`))
  child.stdin.on('error', () => {})
  child.stderr.on('data', (d) => process.stderr.write(d))
  readline.createInterface({ input: child.stdout }).on('line', (line) => {
    const reply = JSON.parse(line)
    const { resolve, reject } = current.waiting.get(reply.id)
    current.waiting.delete(reply.id)
    if ('error' in reply) reject(new Error(reply.error))
    else resolve(reply.result)
  })
  return current
}

function callPy(moduleName, funcName, payload = {}) {
  if (!worker) worker = startWorker()
  const { child, waiting } = worker
  return new Promise((resolve, reject) => {
    const id = ++lastId
    waiting.set(id, { resolve, reject })
    child.stdin.write(`${JSON.stringify({ id, module: moduleName, name: funcName, payload })}\n`)
  })
}

module.exports = { callPy }
