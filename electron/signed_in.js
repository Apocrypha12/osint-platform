const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// The Instagram view is only added to the page on the click, so it needs a moment to appear.
async function waitForPage(findPage, { tries = 30, wait = 500 } = {}) {
  for (let i = 0; i < tries && !findPage(); i += 1) await pause(wait);
}

// Reads one profile as the signed-in account sees it.
async function signedInProfile(instagram, username) {
  const reply = await instagram.getJson(`users/web_profile_info/?username=${encodeURIComponent(username)}`);
  const user = reply.data?.user;
  if (!user) throw new Error('Your Instagram account cannot see this profile.');
  // The full reply carries posts and suggestions that are not needed here.
  const count = (edge) => ({ count: edge?.count ?? null });
  return {
    id: user.id,
    full_name: user.full_name,
    biography: user.biography,
    profile_pic_url: user.profile_pic_url_hd || user.profile_pic_url,
    is_private: user.is_private,
    edge_followed_by: count(user.edge_followed_by),
    edge_follow: count(user.edge_follow),
    edge_owner_to_timeline_media: count(user.edge_owner_to_timeline_media),
  };
}

module.exports = { signedInProfile, waitForPage };
