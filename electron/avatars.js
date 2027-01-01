const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const PHOTO_HOSTS = /(^|\.)(cdninstagram\.com|fbcdn\.net|tiktokcdn(-\w+)?\.com|sc-cdn\.net|twimg\.com)$/;

// Returns the cached profile photo's path, downloading it first if needed, or null.
async function avatarFile({ targetId, url, folder, fetch }) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }
  if (parsed.protocol !== 'https:' || !PHOTO_HOSTS.test(parsed.hostname)) return null;

  // The query signature changes on every check; the path changes only with the photo.
  const key = crypto.createHash('sha1').update(parsed.pathname).digest('hex').slice(0, 12);
  const file = path.join(folder, `avatar_${targetId}_${key}.jpg`);
  if (fs.existsSync(file)) return file;

  const response = await fetch(url, { signal: AbortSignal.timeout(10000) });
  if (!response.ok || !(response.headers.get('content-type') || '').startsWith('image/')) return null;
  fs.mkdirSync(folder, { recursive: true });
  fs.writeFileSync(file, Buffer.from(await response.arrayBuffer()));
  return file;
}

module.exports = { avatarFile };
