/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // GENQUANTAA brand colors
        navy: {
          50: '#f0f4ff',
          100: '#e0e9ff',
          200: '#c0d2ff',
          300: '#90aeff',
          400: '#5b7efc',
          500: '#3358f4',
          600: '#1a3be9',
          700: '#142ccd',
          800: '#1325a6',
          900: '#0d1a7a',
          950: '#0a1260',
        },
        teal: {
          50: '#f0fdfc',
          100: '#ccfbf7',
          200: '#99f6ef',
          300: '#5ceae3',
          400: '#2dd4cc',
          500: '#14b8b0',
          600: '#0d9290',
          700: '#0f7474',
          800: '#115c5d',
          900: '#134c4e',
        },
        violet: {
          50: '#f5f3ff',
          100: '#ede9fe',
          200: '#ddd6fe',
          300: '#c4b5fd',
          400: '#a78bfa',
          500: '#8b5cf6',
          600: '#7c3aed',
          700: '#6d28d9',
          800: '#5b21b6',
          900: '#4c1d95',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        'glow': '0 0 20px rgba(51, 88, 244, 0.15)',
        'glow-teal': '0 0 20px rgba(20, 184, 176, 0.15)',
      },
    },
  },
  plugins: [],
}
