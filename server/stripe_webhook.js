const path = require('path')
require('dotenv').config({ path: path.join(__dirname, '..', '.env') })
const express = require('express')
const Stripe = require('stripe')
const { callPy } = require('../electron/py_bridge')

const { STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, WEBHOOK_PORT = 4242 } = process.env
if (!STRIPE_SECRET_KEY || !STRIPE_WEBHOOK_SECRET) {
  console.error('Set STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET in the .env file first.')
  process.exit(1)
}

const stripe = new Stripe(STRIPE_SECRET_KEY)
const app = express()

// Raw body is required for Stripe signature verification
app.post('/webhook', express.raw({ type: 'application/json' }), async (req, res) => {
  let event
  try {
    event = stripe.webhooks.constructEvent(req.body, req.headers['stripe-signature'], STRIPE_WEBHOOK_SECRET)
  } catch (err) {
    console.error('[webhook] signature verification failed:', err.message)
    return res.status(400).send('Invalid signature')
  }

  try {
    const session = event.data.object
    const finished = ['checkout.session.completed', 'checkout.session.async_payment_succeeded'].includes(event.type)
    // A bank payment can complete the checkout before the money arrives.
    if (finished && session.payment_status === 'paid' && session.metadata?.user_id) {
      const result = await callPy('credits', 'grant_purchase', {
        user_id: Number(session.metadata.user_id),
        package_id: session.metadata.package_id,
        stripe_session_id: session.id,
      })
      console.log('[webhook] granted credits:', result)
    }
    res.json({ received: true })
  } catch (err) {
    console.error('[webhook] handler error:', err.message)
    res.status(500).json({ error: 'Could not add the credits' })
  }
})

// Stripe sends the buyer here, and this page hands over to the app.
app.get('/return', (req, res) => {
  const link = `venice://credits?${req.query.success ? 'success' : 'canceled'}=1`
  res.send(`<!DOCTYPE html><meta charset="utf-8"><title>OSINT Platform</title>
<meta http-equiv="refresh" content="0;url=${link}">
<p><a href="${link}">Go back to OSINT Platform</a></p>`)
})

app.get('/health', (_req, res) => res.send('ok'))

app.listen(WEBHOOK_PORT, '127.0.0.1', () => console.log(`Payment server listening on port ${WEBHOOK_PORT}`))
