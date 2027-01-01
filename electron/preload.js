const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  addTarget: (payload) => ipcRenderer.invoke('add-target', payload),
  checkTarget: (targetId) => ipcRenderer.invoke('check-target', targetId),
  getTargets: () => ipcRenderer.invoke('get-targets'),
  cases: {
    list: () => ipcRenderer.invoke('cases:list'),
    create: (payload) => ipcRenderer.invoke('cases:create', payload),
    detail: (caseId) => ipcRenderer.invoke('cases:detail', caseId),
    targets: () => ipcRenderer.invoke('cases:targets'),
    addTarget: (caseId, targetId) => ipcRenderer.invoke('cases:add-target', { caseId, targetId }),
    removeTarget: (caseId, targetId) => ipcRenderer.invoke('cases:remove-target', { caseId, targetId }),
    exportZip: (caseId) => ipcRenderer.invoke('cases:export', caseId),
  },
  bypass: {
    health: () => ipcRenderer.invoke('bypass:health'),
    state: () => ipcRenderer.invoke('bypass:state'),
    trends: (days) => ipcRenderer.invoke('bypass:trends', { days }),
    alerts: () => ipcRenderer.invoke('bypass:alerts'),
    reenable: (strategy) => ipcRenderer.invoke('bypass:reenable', strategy),
    reprobe: (targetId) => ipcRenderer.invoke('bypass:reprobe', targetId),
  },
  deleteTarget: (id) => ipcRenderer.invoke('delete-target', id),
  getStats: () => ipcRenderer.invoke('get-stats'),
  getFollowerHistory: () => ipcRenderer.invoke('get-follower-history'),
  getLatestPosts: () => ipcRenderer.invoke('get-latest-posts'),
  getActivity: () => ipcRenderer.invoke('get-activity'),
  getProfile: (targetId) => ipcRenderer.invoke('get-profile', targetId),
  openTarget: (targetId) => ipcRenderer.invoke('open-target', targetId),
  openSavedPost: (postId) => ipcRenderer.invoke('open-saved-post', postId),
  getPosts: (targetId) => ipcRenderer.invoke('get-posts', targetId),
  getFollowers: (targetId, limit) => ipcRenderer.invoke('get-followers', targetId, limit),
  fetchPosts: (targetId) => ipcRenderer.invoke('fetch-posts', targetId),
  fetchRecentPosts: () => ipcRenderer.invoke('fetch-recent-posts'),
  downloadPost: (shortcode) => ipcRenderer.invoke('download-post', shortcode),
  downloadStory: (url) => ipcRenderer.invoke('download-story', url),
  usernames: {
    saved: (username) => ipcRenderer.invoke('username-findings', username),
    search: (username, displayName) => ipcRenderer.invoke('username-search', username, displayName),
    open: (url) => ipcRenderer.invoke('username-open', url),
    stop: () => ipcRenderer.invoke('username-stop'),
    onProgress: (cb) => {
      const listener = (_event, now) => cb(now);
      ipcRenderer.on('username-progress', listener);
      return () => ipcRenderer.removeListener('username-progress', listener);
    },
  },
  emails: {
    search: (email) => ipcRenderer.invoke('email-search', email),
  },
  phones: {
    lookup: (phone, section) => ipcRenderer.invoke('phone-lookup', phone, section),
    info: (number) => ipcRenderer.invoke('phone-info', number),
  },
  domains: {
    lookup: (domain) => ipcRenderer.invoke('domain-lookup', domain),
  },
  analysis: (targetId) => ipcRenderer.invoke('target-analysis', targetId),
  hiker: {
    stories: (targetId) => ipcRenderer.invoke('hiker-stories', targetId),
    highlights: (targetId, cursor) => ipcRenderer.invoke('hiker-highlights', targetId, cursor),
    highlight: (targetId, id) => ipcRenderer.invoke('hiker-highlight', targetId, id),
    download: (set) => ipcRenderer.invoke('hiker-download', set),
  },
  getComments: (shortcode, cursor) => ipcRenderer.invoke('get-comments', shortcode, cursor),
  collectComments: (targetId) => ipcRenderer.invoke('collect-comments', targetId),
  stopInstagramJob: () => ipcRenderer.invoke('stop-instagram-job'),
  checkFollows: (targetId) => ipcRenderer.invoke('check-follows', targetId),
  getFollowEvents: (targetId) => ipcRenderer.invoke('get-follow-events', targetId),
  getTargetFollows: () => ipcRenderer.invoke('get-target-follows'),
  getFollowChecks: () => ipcRenderer.invoke('get-follow-checks'),
  onFollowsProgress: (cb) => {
    const listener = (_e, progress) => cb(progress);
    ipcRenderer.on('follows-progress', listener);
    return () => ipcRenderer.removeListener('follows-progress', listener);
  },
  getSettings: () => ipcRenderer.invoke('get-settings'),
  saveSettings: (input) => ipcRenderer.invoke('save-settings', input),
  resetSettings: () => ipcRenderer.invoke('reset-settings'),
  testTelegram: () => ipcRenderer.invoke('test-telegram'),
  onCommentsProgress: (cb) => {
    const listener = (_e, progress) => cb(progress);
    ipcRenderer.on('comments-progress', listener);
    return () => ipcRenderer.removeListener('comments-progress', listener);
  },
  openDownloads: () => ipcRenderer.invoke('open-downloads'),
  getPostsTarget: () => ipcRenderer.invoke('get-posts-target'),
  runScheduler: () => ipcRenderer.invoke('run-scheduler'),
  stopScheduler: () => ipcRenderer.invoke('stop-scheduler'),
  isSchedulerRunning: () => ipcRenderer.invoke('is-scheduler-running'),
  onSchedulerRunning: (cb) => {
    const listener = (_e, running) => cb(running);
    ipcRenderer.on('scheduler-running', listener);
    return () => ipcRenderer.removeListener('scheduler-running', listener);
  },

  downloads: {
    start: (input) => ipcRenderer.invoke('downloads:start', input),
    jobs: () => ipcRenderer.invoke('downloads:jobs'),
    stop: (id) => ipcRenderer.invoke('downloads:stop', id),
    list: () => ipcRenderer.invoke('downloads:list'),
    control: (action, ids) => ipcRenderer.invoke('downloads:control', action, ids),
    queue: (action, name) => ipcRenderer.invoke('downloads:queue', action, name),
    turnOn: () => ipcRenderer.invoke('downloads:turn-on'),
    installGallery: () => ipcRenderer.invoke('downloads:install-gallery'),
  },

  // Feature 1: AI Insights
  insights: {
    generate: (targetId, modules, userId) => ipcRenderer.invoke('insights:generate', { targetId, modules, userId }),
    get: (targetId) => ipcRenderer.invoke('insights:get', { targetId }),
    refresh: (targetId, module, userId) => ipcRenderer.invoke('insights:refresh', { targetId, module, userId }),
  },

  // Feature 2: Comment Sentiment
  sentiment: {
    analyze: (targetId, limit, userId) => ipcRenderer.invoke('sentiment:analyze', { targetId, limit, userId }),
    summary: (targetId) => ipcRenderer.invoke('sentiment:summary', { targetId }),
    topCommenters: (targetId, limit) => ipcRenderer.invoke('sentiment:topCommenters', { targetId, limit }),
  },

  // Feature 3: SEO Pages
  seo: {
    generate: (targetId) => ipcRenderer.invoke('seo:generate', { targetId }),
    list: () => ipcRenderer.invoke('seo:list'),
  },

  // Feature 4: Free Tools
  tools: {
    hashtags: (keyword) => ipcRenderer.invoke('tools:hashtags', { keyword }),
    shadowban: (username) => ipcRenderer.invoke('tools:shadowban', { username }),
    postViewer: (username) => ipcRenderer.invoke('tools:postViewer', { username }),
  },

  // Feature 5: Credits
  credits: {
    balance: (userId) => ipcRenderer.invoke('credits:balance', { userId }),
    signIn: (email) => ipcRenderer.invoke('credits:signIn', { email }),
    costs: () => ipcRenderer.invoke('credits:costs'),
    history: (userId, limit) => ipcRenderer.invoke('credits:history', { userId, limit }),
    packages: () => ipcRenderer.invoke('credits:packages'),
    purchase: (userId, packageId) => ipcRenderer.invoke('credits:purchase', { userId, packageId }),
  },

  // Deep links (Stripe redirects)
  onDeepLink: (cb) => {
    const listener = (_e, payload) => cb(payload)
    ipcRenderer.on('deeplink', listener)
    return () => ipcRenderer.removeListener('deeplink', listener)
  },
});
