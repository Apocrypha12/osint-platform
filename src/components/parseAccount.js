const SITES = [
  ['instagram', /(?:^|\.)instagram\.com$/, /^\/([\w.]+)\/?$/],
  ['tiktok', /(?:^|\.)tiktok\.com$/, /^\/@([\w.]+)(?:\/|$)/],
  ['snapchat', /(?:^|\.)snapchat\.com$/, /^\/(?:@|add\/)([\w.-]+)(?:\/|$)/],
  ['x', /(?:^|\.)(?:x|twitter)\.com$/, /^\/(\w+)(?:\/|$)/],
  ['threads', /(?:^|\.)threads\.(?:net|com)$/, /^\/@([\w.]+)(?:\/|$)/],
  ['facebook', /(?:^|\.)facebook\.com$/, /^\/([\w.]+)\/?$/],
];

// Takes a username, an @name or a pasted profile link, which also says which platform it is.
function parseAccount(text, platform) {
  const input = text.trim();
  if (/^https?:\/\/|^(?:www\.)?[\w-]+\.com\//i.test(input)) {
    const url = new URL(/^https?:/i.test(input) ? input : `https://${input}`);
    const site = SITES.find(([, host]) => host.test(url.hostname.toLowerCase()));
    const name = site && url.pathname.match(site[2])?.[1];
    if (!name) throw new Error('That link is not a profile page. Open the profile and copy its address, or type the username.');
    return { platform: site[0], username: name };
  }
  const username = input.replace(/^@/, '');
  if (!/^[\w.-]+$/.test(username)) throw new Error('Type a username, without spaces, or paste a profile link.');
  return { platform, username };
}

module.exports = { parseAccount };
