import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
// Dev: Vite (5173) proxies /api to the FastAPI dev server (8000).
// Prod: `vite build` emits ../frontend/dist which FastAPI serves on one port.
export default defineConfig({
    plugins: [vue()],
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
            },
        },
    },
    build: {
        outDir: 'dist',
        emptyOutDir: true,
        rollupOptions: {
            output: {
                manualChunks: {
                    // Keep the heavy, lazily-loaded diagram libs out of the main chunk.
                    mermaid: ['mermaid'],
                    vega: ['vega', 'vega-lite', 'vega-embed'],
                },
            },
        },
    },
});
