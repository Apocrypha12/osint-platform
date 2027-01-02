// The person's own posts in Threads page data, however deep they sit.
function ownPosts(data, username) {
  if (!data || typeof data !== 'object') return [];
  const items = Array.isArray(data.thread_items) ? data.thread_items.map((item) => item.post) : [];
  const own = items.filter((post) => post?.code && post.user?.username?.toLowerCase() === username.toLowerCase());
  return own.concat(...Object.values(data).map((value) => ownPosts(value, username)));
}

module.exports = { ownPosts };
