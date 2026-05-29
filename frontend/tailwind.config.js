/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0a0b0d",
        "bg-2": "#111318",
        "bg-3": "#1a1d24",
        border: "#252830",
        text: "#e8e3d8",
        muted: "#6b7280",
        accent: "#c9a84c",
        cyan: "#4ecdc4",
        danger: "#e05c5c",
      },
      fontFamily: {
        mono: ["'IBM Plex Mono'", "monospace"],
        serif: ["'Instrument Serif'", "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};
