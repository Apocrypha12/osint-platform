// Looks for accounts with the same username on other sites.
// The site list is Sherlock's (MIT, see username_sites.LICENSE). Checking each find against a
// made-up name, to drop sites that "find" anything, is the idea Maigret uses.
const crypto = require('crypto');
const SITES = require('./username_sites.json');

const AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:129.0) Gecko/20100101 Firefox/129.0';

const fill = (value, name) => {
  if (typeof value === 'string') return value.replaceAll('{}', name);
  if (Array.isArray(value)) return value.map((v) => fill(v, name));
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, fill(v, name)]));
  }
  return value;
};

function allowsName(site, name) {
  if (!site.regexCheck) return true;
  try {
    return new RegExp(site.regexCheck).test(name);
  } catch {
    return true; // A few patterns are written for Python only.
  }
}

// A request that ignores its own time limit still cannot hold up the search.
function probe(site, name, request, limit) {
  let timer;
  const gaveUp = new Promise((resolve) => {
    timer = setTimeout(resolve, limit, null);
  });
  return Promise.race([ask(site, name, request, limit), gaveUp]).finally(() => clearTimeout(timer));
}

// true: the account exists. false: it does not. null: the site did not answer usefully.
async function ask(site, name, request, limit) {
  const types = [].concat(site.errorType);
  try {
    const reply = await request(fill(site.urlProbe || site.url, name), {
      method: site.request_method || 'GET',
      headers: { 'User-Agent': AGENT, ...(site.request_payload && { 'Content-Type': 'application/json' }), ...site.headers },
      body: site.request_payload ? JSON.stringify(fill(site.request_payload, name)) : undefined,
      redirect: types.includes('response_url') ? 'manual' : 'follow',
      signal: AbortSignal.timeout(limit),
    });
    // Blocked or overloaded says nothing about the account.
    if (reply.status === 403 || reply.status === 429 || reply.status >= 500) return null;
    if (reply.status < 200 || reply.status >= 300) return false;
    if ([].concat(site.errorCode ?? []).includes(reply.status)) return false;
    if (!types.includes('message')) return true;
    const body = await reply.text();
    return ![].concat(site.errorMsg).some((message) => body.includes(message));
  } catch {
    return null;
  }
}

async function searchUsername(username, options = {}) {
  const { sites = SITES, request = fetch, workers = 30, limit = 8000, deadline = 120000 } = options;
  const { onProgress = () => {}, isStopped = () => false } = options;
  if (!/^[\w.-]{2,40}$/.test(username)) throw new Error('Enter a username: letters, numbers, dots, dashes or underscores.');
  const queue = Object.entries(sites).filter(([, s]) => s.url && !s.isNSFW && allowsName(s, username));
  const checked = queue.length;
  const madeUp = `zq${crypto.randomBytes(6).toString('hex')}`;
  const found = [];
  let unanswered = 0;
  let done = 0;
  const end = Date.now() + deadline;
  const over = () => isStopped() || Date.now() > end;

  const work = async () => {
    while (queue.length && !over()) {
      const [name, site] = queue.shift();
      const exists = await probe(site, username, request, limit);
      if (exists === null) unanswered += 1;
      if (exists && (await probe(site, madeUp, request, limit)) === false) {
        found.push({ site: name, url: fill(site.url, username) });
      }
      done += 1;
      onProgress({ done, total: checked, found: [...found] });
    }
  };
  await Promise.all(Array.from({ length: workers }, work));
  return { found: found.sort((a, b) => a.site.localeCompare(b.site)), checked: done, total: checked, unanswered };
}

module.exports = { searchUsername };
