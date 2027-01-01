// The pages use light-theme class names; these values make the same names fit the app's dark theme.
const gray = {
  50: '#1a1a1a', 100: '#262626', 200: '#363636', 300: '#4a4a4a', 400: '#8e8e8e',
  500: '#a8a8a8', 600: '#c7c7c7', 700: '#dedede', 800: '#efefef', 900: '#f5f5f5',
};
const red = { 50: '#2b1415', 100: '#3a191b', 200: '#5c2527', 300: '#6b2a2d', 600: '#d93036', 700: '#b3262b' };
const green = { 50: '#12260f' };
const indigo = { 50: '#0b2336', 100: '#10304a', 200: '#16405f', 500: '#0095f6', 600: '#0095f6', 700: '#1877f2' };
const all = (color) => ({ 600: color, 700: color, 800: color });

// Preflight would reset the styles of the older pages.
module.exports = {
  content: ['./src/**/*.{js,jsx}'],
  corePlugins: { preflight: false },
  theme: {
    extend: {
      colors: {
        gray, red, green, emerald: green, indigo,
        purple: { 600: '#1877f2' }, amber: { 50: '#2e260f' }, blue: { 50: '#0b2336', 200: '#16405f' },
      },
      textColor: {
        red: all('#ff8a8a'), green: all('#58c322'), emerald: all('#58c322'),
        amber: all('#fccc63'), indigo: all('#6cbcff'), blue: all('#6cbcff'),
      },
    },
  },
};
