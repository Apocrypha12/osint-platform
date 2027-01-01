// Preflight would reset the styles of the older pages.
module.exports = {
  content: ['./src/**/*.{js,jsx}'],
  corePlugins: { preflight: false },
};
