const { getJson } = require('./stories');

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

async function getComments(session, shortcode, cursor) {
  const query = new URLSearchParams({ can_support_threading: 'true', permalink_enabled: 'false' });
  if (cursor) query.set('min_id', cursor);
  const data = await getJson(session, `media/${mediaId(shortcode)}/comments/?${query}`);
  return {
    comments: (data.comments || []).map(toComment),
    next: (data.has_more_headload_comments && data.next_min_id) || null,
  };
}

module.exports = { getComments, mediaId };
