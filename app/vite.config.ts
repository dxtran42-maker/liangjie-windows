import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";
import process from "node:process";
const host = process.env.TAURI_DEV_HOST;

/**
 * Two builds from one code base:
 *  - the desktop app (default mode), packaged by Tauri;
 *  - the phone app (`--mode web`, see `npm run build:web`): an installable PWA served by
 *    the cloud server, which keeps its screens and audio for use with no signal.
 */
export default defineConfig(({ mode }) => {
  const web = mode === "web";
  return {
    define: web ? { "import.meta.env.VITE_PLATFORM": JSON.stringify("web") } : {},
    publicDir: web ? "public-web" : "public",
    build: web ? { outDir: "dist-web", emptyOutDir: true } : undefined,
    plugins: [
      react(),
      ...(web
        ? [
            VitePWA({
              registerType: "autoUpdate",
              injectRegister: "script",
              includeAssets: ["apple-touch-icon.png"],
              manifest: {
                name: "LiangJie 良师",
                short_name: "LiangJie",
                description: "Your Mandarin study plan, on the go.",
                lang: "en",
                start_url: "/",
                scope: "/",
                display: "standalone",
                orientation: "portrait",
                background_color: "#f7f3ea",
                theme_color: "#c23b22",
                icons: [
                  { src: "icon-192.png", sizes: "192x192", type: "image/png" },
                  { src: "icon-512.png", sizes: "512x512", type: "image/png" },
                  { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
                ],
              },
              workbox: {
                navigateFallback: "/index.html",
                navigateFallbackDenylist: [/^\/v1\//],
                cleanupOutdatedCaches: true,
                runtimeCaching: [
                  {
                    // Audio and stroke data never change: keep them once fetched.
                    urlPattern: ({ url }) => url.pathname === "/v1/tts" || url.pathname.startsWith("/v1/strokes/"),
                    handler: "CacheFirst",
                    options: { cacheName: "lj-media", expiration: { maxEntries: 3000, maxAgeSeconds: 60 * 60 * 24 * 90 } },
                  },
                  {
                    // Everything else the app reads: fresh when online, the last copy when not.
                    urlPattern: ({ url, request }) => url.pathname.startsWith("/v1/") && request.method === "GET" && url.pathname !== "/v1/health",
                    handler: "NetworkFirst",
                    options: { cacheName: "lj-api", networkTimeoutSeconds: 6, expiration: { maxEntries: 400, maxAgeSeconds: 60 * 60 * 24 * 14 } },
                  },
                ],
              },
            }),
          ]
        : []),
    ],

    // Vite options tailored for Tauri development and only applied in `tauri dev` or `tauri build`
    //
    // 1. prevent Vite from obscuring rust errors
    clearScreen: false,
    // 2. tauri expects a fixed port, fail if that port is not available
    server: {
      port: 1420,
      strictPort: true,
      host: host || false,
      hmr: host
        ? {
            protocol: "ws",
            host,
            port: 1421,
          }
        : undefined,
      watch: {
        // 3. tell Vite to ignore watching `src-tauri`
        ignored: ["**/src-tauri/**"],
      },
    },
  };
});
