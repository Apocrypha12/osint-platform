const fs = require('fs')

const DEFAULTS = {
  pollingInterval: 24,
  autoPolling: true,
  mediaDownload: true,
  notifications: true,
  telegramBot: false,
  telegramChatId: '',
}

// The bot token is encrypted on disk and never sent back to the page.
function createSettings({ file, safeStorage }) {
  const read = () => {
    try {
      return JSON.parse(fs.readFileSync(file, 'utf8'))
    } catch (err) {
      if (err.code === 'ENOENT') return {}
      throw err
    }
  }

  const get = () => {
    const { botToken, ...saved } = read()
    return { ...DEFAULTS, ...saved, hasBotToken: Boolean(botToken) }
  }

  const token = () => {
    const { botToken } = read()
    return botToken ? safeStorage.decryptString(Buffer.from(botToken, 'base64')) : null
  }

  function save(input) {
    const interval = Number(input.pollingInterval)
    if (!Number.isInteger(interval) || interval < 1 || interval > 720) {
      throw new Error('The polling interval must be a whole number from 1 to 720 hours.')
    }
    const next = {
      pollingInterval: interval,
      autoPolling: Boolean(input.autoPolling),
      mediaDownload: Boolean(input.mediaDownload),
      notifications: Boolean(input.notifications),
      telegramBot: Boolean(input.telegramBot),
      telegramChatId: String(input.telegramChatId || '').trim(),
      botToken: read().botToken,
    }
    const newToken = String(input.botToken || '').trim()
    if (newToken) {
      if (!/^\d+:[\w-]+$/.test(newToken)) throw new Error('That does not look like a bot token from @BotFather.')
      next.botToken = safeStorage.encryptString(newToken).toString('base64')
    }
    if (next.telegramBot && !(next.botToken && /^(-?\d+|@\w+)$/.test(next.telegramChatId))) {
      throw new Error('Telegram needs both a bot token and a chat ID.')
    }
    fs.writeFileSync(file, JSON.stringify(next, null, 2))
    return get()
  }

  function reset() {
    fs.rmSync(file, { force: true })
    return get()
  }

  return { get, save, reset, token }
}

async function sendTelegram(token, chatId, text) {
  const response = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ chat_id: chatId, text: text.slice(0, 4000) }),
  }).catch(() => {
    throw new Error('Could not reach Telegram.')
  })
  const reply = await response.json()
  if (!reply.ok) throw new Error(`Telegram refused: ${reply.description}`)
}

module.exports = { createSettings, sendTelegram }
