export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        display: ['Fraunces', 'Georgia', 'serif'],
      },
      colors: {
        paper: { DEFAULT: '#f6efe0', deep: '#eadfc6', card: '#fffaf0' },
        ink: { DEFAULT: '#2a2438', soft: '#5d566e' },
        coral: '#e2553d',
        gold: '#f2b134',
        sky: '#4fb4ff',
      },
    },
  },
  plugins: [],
}
