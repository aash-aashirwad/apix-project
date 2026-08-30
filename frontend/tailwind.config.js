/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 0: "#070B14", 1: "#0B1220" },
        panel: "#121B2E",
        border: { DEFAULT: "#243252", soft: "#1A2438" },
        amber: { DEFAULT: "#F5A623", dim: "#3A2C10" },
        signal: { green: "#34D399", greenDim: "#0F2E24", red: "#F87171", redDim: "#341717" },
        text: { DEFAULT: "#E8ECF3", dim: "#9AA6BC", mute: "#5A6785" },
      },
      fontFamily: {
        display: ["'Space Grotesk'", "sans-serif"],
        body: ["Inter", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
      animation: {
        "pulse-slow": "pulse 2.4s ease-in-out infinite",
        "ticker": "ticker 38s linear infinite",
        "flap-in": "flapIn 0.5s cubic-bezier(0.2, 0.8, 0.3, 1) both",
      },
      keyframes: {
        ticker: {
          from: { transform: "translateX(0)" },
          to: { transform: "translateX(-50%)" },
        },
        flapIn: {
          "0%": { transform: "rotateX(90deg)", opacity: "0" },
          "100%": { transform: "rotateX(0deg)", opacity: "1" },
        },
      },
    },
  },
  plugins: [],
}
