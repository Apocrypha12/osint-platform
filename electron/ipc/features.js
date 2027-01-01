const { ipcMain, shell } = require('electron')
const Stripe = require('stripe')
const { callPy } = require('../py_bridge')

// Charges for an action first and gives the credits back if it fails
async function withCredits(userId, action, fn) {
  if (!userId) throw new Error('LOGIN_REQUIRED')
  const cost = await callPy('credits', 'deduct_credits', { user_id: userId, action })
  try {
    return await fn()
  } catch (e) {
    await callPy('credits', 'refund_credits', { user_id: userId, amount: cost, action })
      .catch((err) => console.error('[credits] refund failed:', err.message))
    throw e
  }
}

const WEBHOOK_URL = `http://127.0.0.1:${process.env.WEBHOOK_PORT || 4242}`

async function purchase(userId, packageId) {
  if (!process.env.STRIPE_SECRET_KEY) throw new Error('Payments are not set up yet. Add STRIPE_SECRET_KEY to the .env file.')
  const pkg = (await callPy('credits', 'get_credit_packages'))[packageId]
  if (!pkg) throw new Error(`Unknown package ${packageId}`)
  await callPy('credits', 'get_user_credits', { user_id: userId })

  // Credits arrive through the payment server, so nobody should pay while it is down.
  const ready = await fetch(`${WEBHOOK_URL}/health`).then((r) => r.ok, () => false)
  if (!ready) throw new Error('The payment server is not running. Start it with: npm run webhook')

  const session = await new Stripe(process.env.STRIPE_SECRET_KEY).checkout.sessions.create({
    mode: 'payment',
    line_items: [{
      quantity: 1,
      price_data: {
        currency: 'usd',
        unit_amount: Math.round(pkg.price * 100),
        product_data: { name: `${pkg.credits} credits` },
      },
    }],
    success_url: `${WEBHOOK_URL}/return?success=1`,
    cancel_url: `${WEBHOOK_URL}/return?canceled=1`,
    metadata: { user_id: String(userId), package_id: packageId },
  })
  await shell.openExternal(session.url)
}

function registerFeatureHandlers() {
  // ---- 1. AI Insights (gated) ----
  ipcMain.handle('insights:generate', async (_e, { targetId, modules, userId }) =>
    withCredits(userId, 'insights:generate', () =>
      callPy('insights', 'generate_insights', { target_id: targetId, modules })))

  ipcMain.handle('insights:get', async (_e, { targetId }) =>
    callPy('insights', 'get_insights', { target_id: targetId }))

  ipcMain.handle('insights:refresh', async (_e, { targetId, module, userId }) =>
    withCredits(userId, 'insights:refresh', () =>
      callPy('insights', 'refresh_module', { target_id: targetId, module })))

  // ---- 2. Comment sentiment (gated) ----
  ipcMain.handle('sentiment:analyze', async (_e, { targetId, limit = 500, userId }) =>
    withCredits(userId, 'sentiment:analyze', () =>
      callPy('sentiment', 'batch_analyze_comments', { target_id: targetId, limit })))

  ipcMain.handle('sentiment:summary', async (_e, { targetId }) =>
    callPy('sentiment', 'get_sentiment_stats', { target_id: targetId }))

  ipcMain.handle('sentiment:topCommenters', async (_e, { targetId, limit = 10 }) =>
    callPy('sentiment', 'get_top_commenters', { target_id: targetId, limit }))

  // ---- 3. SEO pages ----
  ipcMain.handle('seo:generate', async (_e, { targetId }) =>
    callPy('seo_generator', 'generate_seo_pages_for_target', { target_id: targetId }))

  ipcMain.handle('seo:list', async () =>
    callPy('seo_generator', 'list_all_pages', {}))

  // ---- 4. Free tools (ungated — acquisition funnel) ----
  ipcMain.handle('tools:hashtags', async (_e, { keyword }) =>
    callPy('seo_generator', 'generate_hashtag_suggestions', { category: keyword }))

  ipcMain.handle('tools:shadowban', async (_e, { username }) =>
    callPy('seo_generator', 'check_shadowban', { username }))

  ipcMain.handle('tools:postViewer', async (_e, { username }) =>
    callPy('seo_generator', 'post_viewer', { username }))

  // ---- 5. Credits ----
  ipcMain.handle('credits:balance', async (_e, { userId }) =>
    callPy('credits', 'get_user_credits', { user_id: userId }))

  ipcMain.handle('credits:history', async (_e, { userId, limit = 50 }) =>
    callPy('credits', 'get_transaction_history', { user_id: userId, limit }))

  ipcMain.handle('credits:packages', async () =>
    callPy('credits', 'get_credit_packages', {}))

  ipcMain.handle('credits:purchase', (_e, { userId, packageId }) => purchase(userId, packageId))

  ipcMain.handle('credits:signIn', async (_e, { email }) =>
    callPy('credits', 'sign_in', { email }))

  ipcMain.handle('credits:costs', async () => callPy('credits', 'get_credit_costs'))
}

module.exports = { registerFeatureHandlers }
