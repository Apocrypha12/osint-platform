const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  addTarget: (payload) => ipcRenderer.invoke('add-target', payload),
  getTargets: () => ipcRenderer.invoke('get-targets'),
  deleteTarget: (id) => ipcRenderer.invoke('delete-target', id),
  getStats: () => ipcRenderer.invoke('get-stats'),
  getFollowerHistory: () => ipcRenderer.invoke('get-follower-history'),
  getActivity: () => ipcRenderer.invoke('get-activity'),
  getProfile: (targetId) => ipcRenderer.invoke('get-profile', targetId),
  getPosts: (targetId) => ipcRenderer.invoke('get-posts', targetId),
  getFollowers: (targetId, limit) => ipcRenderer.invoke('get-followers', targetId, limit),
  fetchPosts: (targetId) => ipcRenderer.invoke('fetch-posts', targetId),
  downloadPost: (shortcode) => ipcRenderer.invoke('download-post', shortcode),
  downloadStory: (url) => ipcRenderer.invoke('download-story', url),
  getComments: (shortcode, cursor) => ipcRenderer.invoke('get-comments', shortcode, cursor),
  openDownloads: () => ipcRenderer.invoke('open-downloads'),
  getPostsTarget: () => ipcRenderer.invoke('get-posts-target'),
  runScheduler: () => ipcRenderer.invoke('run-scheduler'),
  stopScheduler: () => ipcRenderer.invoke('stop-scheduler'),
  // Premium features
  getInsights: (targetId) => ipcRenderer.invoke('get-insights', targetId),
  analyzeSentiment: (targetId) => ipcRenderer.invoke('analyze-sentiment', targetId),
  grantCredits: (payload) => ipcRenderer.invoke('grant-credits', payload),
  getCreditsBalance: (userId) => ipcRenderer.invoke('get-credits-balance', userId),
  storyViewer: (username) => ipcRenderer.invoke('story-viewer', username),
  postViewer: (username, postId) => ipcRenderer.invoke('post-viewer', username, postId),
  hashtagGenerator: (seedText) => ipcRenderer.invoke('hashtag-generator', seedText),
  generateSeoPages: (targets) => ipcRenderer.invoke('generate-seo-pages', targets),
  // Settings
  saveSettings: (settings) => ipcRenderer.invoke('save-settings', settings),
  loadSettings: () => ipcRenderer.invoke('load-settings'),
});
