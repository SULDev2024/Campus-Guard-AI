import { defineConfig } from 'vite'

const apiTarget = process.env.CAMPUSGUARD_API_TARGET || 'http://127.0.0.1:8000'

export default defineConfig({
  // Keep the rarely changing shared rendering engine cacheable across app changes.
  build:{rolldownOptions:{output:{codeSplitting:{groups:[{debugName:'shared-three-renderer',name(id){return id.includes('/node_modules/three/')?'three-engine':null}}]}}}},
  server: {
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/ws': { target: apiTarget.replace(/^http/, 'ws'), ws: true },
    },
  },
})
