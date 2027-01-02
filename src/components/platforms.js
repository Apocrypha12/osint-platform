const NAMES = {
  instagram: 'Instagram',
  tiktok: 'TikTok',
  snapchat: 'Snapchat',
  x: 'X',
  threads: 'Threads',
  facebook: 'Facebook',
};

// The platforms whose posts the app can save.
export const WITH_POSTS = ['instagram', 'tiktok', 'snapchat', 'x', 'threads'];

export const platformName = (platform) => NAMES[platform] || platform;
