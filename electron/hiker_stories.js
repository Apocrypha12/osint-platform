// Stories and highlights through HikerAPI, so no Instagram login is used. Each call is paid.
const API = 'https://api.hikerapi.com/v2';
const MEDIA_HOST = /(^|\.)(cdninstagram\.com|fbcdn\.net)$/;
const REASONS = { 401: 'the key was rejected', 402: 'the account has no balance left', 429: 'too many requests' };

async function call(path, query, key, request = fetch) {
  if (!key) throw new Error('Add HIKERAPI_KEY to .env to use stories and highlights without a login.');
  const reply = await request(`${API}/${path}?${new URLSearchParams(query)}`, { headers: { 'x-access-key': key } });
  if (!reply.ok) throw new Error(`HikerAPI: ${REASONS[reply.status] || 'request failed'} (${reply.status})`);
  return reply.json();
}

// An unknown reply is an error, so it is not shown as "nothing there".
const unexpected = (data) => new Error(`HikerAPI sent an unexpected reply (fields: ${Object.keys(data.response || data).join(', ')})`);

const safe = (url) => {
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' && MEDIA_HOST.test(parsed.hostname) ? url : null;
  } catch {
    return null;
  }
};

const largest = (versions) =>
  (versions || []).reduce((best, v) => (!best || (v.width || 0) > (best.width || 0) ? v : best), null);

function toItem(item) {
  const video = safe(item.video_url || largest(item.video_versions)?.url);
  const image = safe(item.thumbnail_url || largest(item.image_versions2?.candidates)?.url);
  const taken = typeof item.taken_at === 'number' ? item.taken_at * 1000 : Date.parse(item.taken_at);
  return {
    pk: String(item.pk || item.id).split('_')[0],
    video: Boolean(video),
    url: video || image,
    image: image || null,
    date: new Date(taken || 0).toISOString().slice(0, 10),
  };
}

const toItems = (list) => list.map(toItem).filter((i) => i.url && /^\d+$/.test(i.pk));

async function getStories(userId, key, request) {
  const data = await call('user/stories', { user_id: userId }, key, request);
  // Instagram sends an empty reel when nothing was posted in the last 24 hours.
  if (data.reel === null) return [];
  if (!Array.isArray(data.reel?.items)) throw unexpected(data);
  return toItems(data.reel.items);
}

async function getHighlights(userId, key, cursor, request) {
  const data = await call('user/highlights', { user_id: userId, ...(cursor && { page_id: cursor }) }, key, request);
  const tray = data.response?.tray;
  if (!Array.isArray(tray)) throw unexpected(data);
  return {
    highlights: tray.map((h) => ({
      id: String(h.pk || h.id).replace('highlight:', ''),
      title: h.title || 'Highlight',
      cover: safe(h.cover_media?.cropped_image_version?.url || h.cover_media?.thumbnail_url),
      count: h.media_count ?? null,
    })),
    next: data.next_page_id || null,
  };
}

async function getHighlight(id, key, request) {
  const data = await call('highlight/by/id', { id }, key, request);
  const body = data.response || data;
  const reel = body.reels?.[`highlight:${id}`] || body.reels_media?.[0] || body.highlight || body;
  if (!Array.isArray(reel.items)) throw unexpected(data);
  return toItems(reel.items);
}

module.exports = { getStories, getHighlights, getHighlight, toItem };
