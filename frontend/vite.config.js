import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    // FlightPathGlobe is already lazy-loaded (see App.jsx's React.lazy),
    // so three.js only downloads after the main dashboard is interactive.
    // This explicit chunking just keeps the vendor split predictable.
    // NOTE: this Vite version builds on Rolldown, which requires
    // manualChunks as a function, not an object map (the older Rollup
    // form) — caught by actually running the build, not assumed.
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("node_modules")) {
            if (id.includes("three") || id.includes("@react-three")) return "three-vendor";
            if (id.includes("recharts")) return "chart-vendor";
            if (id.includes("framer-motion")) return "motion-vendor";
          }
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
})
