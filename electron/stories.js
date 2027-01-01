const fs = require('fs');
const path = require('path');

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

async function downloadStory(instagram, url, outDir) {
  const target = parseStoryUrl(url);
  if (!target) throw new Error('Open a story or highlight below first.');

  let items;
  let owner;
  let prefix;
  if (target.kind === 'highlight') {
    const data = await instagram.getJson(`feed/reels_media/?reel_ids=highlight%3A${target.id}`);
    const reel = data.reels && data.reels[`highlight:${target.id}`];
    if (!reel) throw new Error('Instagram did not return this highlight.');
    items = reel.items;
    owner = reel.user.username;
    prefix = `highlight_${target.id}`;
  } else {
    const data = await instagram.getJson(`media/${target.id}/info/`);
    items = data.items;
    owner = items[0].user.username;
    prefix = 'story';
  }
  if (!/^[\w.]+$/.test(owner) || /^\.+$/.test(owner)) throw new Error('Unexpected account name');

  const folder = path.join(outDir, owner);
  fs.mkdirSync(folder, { recursive: true });
  for (const file of items.map(mediaFile)) {
    fs.writeFileSync(
      path.join(folder, `${file.date}_${prefix}_${file.pk}.${file.extension}`),
      await instagram.getFile(file.url)
    );
  }
  return { count: items.length, folder };
}

module.exports = { downloadStory, parseStoryUrl };
