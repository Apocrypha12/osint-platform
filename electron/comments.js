const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';

// A shortcode is the post's numeric id written in base 64.
function mediaId(shortcode) {
  if (!/^[\w-]{5,15}$/.test(shortcode)) throw new Error('Not a valid post');
  return [...shortcode].reduce((id, ch) => id * 64n + BigInt(ALPHABET.indexOf(ch)), 0n).toString();
}

const toComment = (c) => ({
  id: String(c.pk),
  username: c.user.username,
  text: c.text,
  likes: c.comment_like_count || 0,
  replies: c.child_comment_count || 0,
  time: c.created_at * 1000,
});

async function getComments(instagram, shortcode, cursor) {
  const query = new URLSearchParams({ can_support_threading: 'true', permalink_enabled: 'false' });
  if (cursor) query.set('min_id', cursor);
  const data = await instagram.getJson(`media/${mediaId(shortcode)}/comments/?${query}`);
  return {
    comments: (data.comments || []).map(toComment),
    next: (data.has_more_headload_comments && data.next_min_id) || null,
  };
}

// Instagram sends about 15 comments a page.
const MAX_PAGES = 10;
const pause = () => new Promise((resolve) => setTimeout(resolve, 2000 + Math.random() * 1500));

// Reads the comments of each post in turn. The first error ends the run, so a refusal is not repeated.
async function collectComments({ instagram, shortcodes, save, onProgress, isStopped, wait = pause }) {
  let saved = 0;
  let done = 0;
  for (const shortcode of shortcodes) {
    let cursor = null;
    for (let page = 0; page < MAX_PAGES && (page === 0 || cursor); page += 1) {
      if (isStopped()) return { saved, done };
      const { comments, next } = await getComments(instagram, shortcode, cursor);
      saved += await save(shortcode, comments);
      cursor = next;
      onProgress({ done, total: shortcodes.length, saved });
      await wait();
    }
    done += 1;
  }
  return { saved, done };
}

async function getCommentsFromEmbed(shortcode) {
  const url = `https://www.instagram.com/p/${shortcode}/embed/captioned/`;
  const response = await fetch(url, {
    headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' },
    timeout: 20000,
  });
  if (!response.ok) throw new Error(`Failed to fetch embed: ${response.statusText}`);

  const html = await response.text();
  const match = html.match(/window\.__additionalDataLoaded\([^,]+,\s*(\{[\s\S]*?\})\);/);
  if (!match) return { comments: [] };

  const data = JSON.parse(match[1]);
  const comments = [];

  // Extract comments from the embed data structure
  if (data.media && data.media.comments && data.media.comments.edges) {
    for (const edge of data.media.comments.edges) {
      const c = edge.node;
      comments.push({
        id: c.id,
        username: c.owner?.username || 'unknown',
        text: c.text || '',
        likes: c.edge_liked_by?.count || 0,
        replies: 0,
        time: c.created_at ? c.created_at * 1000 : Date.now(),
      });
    }
  }

  return { comments, next: null };
}

module.exports = { collectComments, getComments, getCommentsFromEmbed, mediaId };
