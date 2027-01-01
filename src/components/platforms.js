const NAMES = {
  instagram: 'Instagram',
  tiktok: 'TikTok',
  snapchat: 'Snapchat',
  x: 'X',
  threads: 'Threads',
  facebook: 'Facebook',
};

export const platformName = (platform) => NAMES[platform] || platform;
