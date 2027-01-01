const http = require('http');

const RETURN_PAGE = `<!DOCTYPE html><meta charset="utf-8"><title>OSINT Platform</title>
<p>You can close this tab and go back to OSINT Platform.</p>`;

// Stripe needs a web address to send the buyer back to, so a small local page catches the return.
function startReturnServer(onReturn) {
  return new Promise((resolve, reject) => {
    const server = http.createServer((request, response) => {
      if (request.url !== '/return') {
        response.writeHead(404).end();
        return;
      }
      response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end(RETURN_PAGE);
      onReturn();
    });
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

function createPayments({ stripe, python, openUrl, onReturn }) {
  let returnServer = null;

  return {
    async buy(packageId) {
      const { credits, price_cents: price } = await python('credits.package', { package_id: packageId });
      returnServer = returnServer || (await startReturnServer(onReturn));
      const returnUrl = `http://127.0.0.1:${returnServer.address().port}/return`;
      const session = await stripe().checkout.sessions.create({
        mode: 'payment',
        line_items: [
          {
            quantity: 1,
            price_data: { currency: 'usd', unit_amount: price, product_data: { name: `${credits} credits` } },
          },
        ],
        success_url: returnUrl,
        cancel_url: returnUrl,
      });
      await python('credits.start_checkout', { package_id: packageId, session_id: session.id });
      await openUrl(session.url);
    },

    // Asks Stripe about every payment page opened here, so closing the browser early loses nothing.
    async check() {
      let granted = 0;
      for (const id of await python('credits.open_checkouts')) {
        const session = await stripe().checkout.sessions.retrieve(id);
        const paid = session.payment_status === 'paid';
        if (paid || session.status === 'expired') {
          granted += (await python('credits.finish_checkout', { session_id: id, paid })).granted;
        }
      }
      return { granted };
    },
  };
}

module.exports = { createPayments };
