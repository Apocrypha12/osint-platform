const fs = require('fs');
const path = require('path');

// Public id Instagram's own website sends with its requests.
const WEB_APP_ID = '936619743392459';
const MEDIA_HOST = /(^|\.)(cdninstagram\.com|fbcdn\.net)$/;

function parseStoryUrl(url) {
  const { hostname, pathname } = new URL(url);
  if (hostname !== 'www.instagram.com') return null;
  const highlight = pathname.match(/^\/stories\/highlights\/(\d+)\/?$/);
  if (highlight) return { kind: 'highlight', id: highlight[1] };
  const story = pathname.match(/^\/stories\/[\w.]+\/(\d+)\/?$/);
  return story ? { kind: 'story', id: story[1] } : null;
}

const largest = (versions) =>
  versions.reduce((best, v) => ((v.width || 0) > (best.width || 0) ? v : best));

function mediaFile(item) {
  const isVideo = Boolean(item.video_versions && item.video_versions.length);
  const { url } = largest(isVideo ? item.video_versions : item.image_versions2.candidates);
  if (!MEDIA_HOST.test(new URL(url).hostname)) throw new Error('Unexpected media address');
  const date = new Date(item.taken_at * 1000).toISOString().slice(0, 10);
  return { url, date, pk: String(item.pk), extension: isVideo ? 'mp4' : 'jpg' };
}

async function getJson(session, apiPath) {
  const response = await session.fetch(`https://www.instagram.com/api/v1/${apiPath}`, {
    headers: { 'X-IG-App-ID': WEB_APP_ID },
    credentials: 'include',
  });
  const type = response.headers.get('content-type') || '';
  if (!response.ok || !type.includes('json')) {
    throw new Error(`Instagram refused (${response.status}). Log in to Instagram in the view on this page, then try again.`);
  }
  return response.json();
}

async function downloadStory(session, url, outDir) {
  const target = parseStoryUrl(url);
  if (!target) throw new Error('Open a story or highlight below first.');

  let items;
  let owner;
  let prefix;
  if (target.kind === 'highlight') {
    const data = await getJson(session, `feed/reels_media/?reel_ids=highlight%3A${target.id}`);
    const reel = data.reels && data.reels[`highlight:${target.id}`];
    if (!reel) throw new Error('Instagram did not return this highlight.');
    items = reel.items;
    owner = reel.user.username;
    prefix = `highlight_${target.id}`;
  } else {
    const data = await getJson(session, `media/${target.id}/info/`);
    items = data.items;
    owner = items[0].user.username;
    prefix = 'story';
  }
  if (!/^[\w.]+$/.test(owner) || /^\.+$/.test(owner)) throw new Error('Unexpected account name');

  const folder = path.join(outDir, owner);
  fs.mkdirSync(folder, { recursive: true });
  for (const file of items.map(mediaFile)) {
    const response = await session.fetch(file.url);
    if (!response.ok) throw new Error(`Media download failed (${response.status})`);
    fs.writeFileSync(
      path.join(folder, `${file.date}_${prefix}_${file.pk}.${file.extension}`),
      Buffer.from(await response.arrayBuffer())
    );
  }
  return { count: items.length, folder };
}

module.exports = { downloadStory, getJson, parseStoryUrl };
