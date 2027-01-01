class LoginNeeded extends Error {
  constructor() {
    super('You are not signed in to Instagram in this app.');
    this.loginNeeded = true;
  }
}

const SITE = 'https://www.instagram.com';
// Public id Instagram's own website sends with its requests.
const WEB_APP_ID = '936619743392459';

// Runs inside the embedded Instagram page, so the request is the same as the site's own.
async function requestInPage(apiPath, appId) {
  const csrf = document.cookie.match(/csrftoken=([^;]+)/);
  const response = await fetch(`/api/v1/${apiPath}`, {
    credentials: 'include',
    redirect: 'manual',
    headers: {
      'X-IG-App-ID': appId,
      'X-CSRFToken': csrf ? csrf[1] : '',
      'X-Requested-With': 'XMLHttpRequest',
    },
  });
  if (response.type === 'opaqueredirect') return { redirected: true };
  return { status: response.status, body: await response.text() };
}

function parseReply({ redirected, status, body }) {
  if (redirected) throw new LoginNeeded();
  let data = null;
  try {
    data = JSON.parse(body);
  } catch {
    // Instagram answers with an HTML page when it wants a login or a check.
  }
  if (status === 200 && data && data.status !== 'fail') return data;
  const reason = (data && data.message) || 'it sent a web page instead of data';
  throw new Error(`Instagram refused (${status}: ${reason})`);
}

function createInstagram(session, findPage) {
  return {
    async getJson(apiPath) {
      const [login] = await session.cookies.get({ url: SITE, name: 'sessionid' });
      if (!login) throw new LoginNeeded();
      const page = findPage();
      if (!page) throw new Error('The Instagram view is still loading. Try again in a moment.');
      const call = `(${requestInPage})(${JSON.stringify(apiPath)}, ${JSON.stringify(WEB_APP_ID)})`;
      return parseReply(await page.executeJavaScript(call));
    },

    async getFile(url) {
      const response = await session.fetch(url);
      if (!response.ok) throw new Error(`Media download failed (${response.status})`);
      return Buffer.from(await response.arrayBuffer());
    },
  };
}

// Chromium writes cookies to disk in batches, so a login could be lost if the app is closed abruptly.
function keepLogin(session) {
  session.cookies.on('changed', (_event, cookie) => {
    if (cookie.name === 'sessionid') session.cookies.flushStore().catch(console.error);
  });
}

module.exports = { createInstagram, keepLogin, parseReply };
