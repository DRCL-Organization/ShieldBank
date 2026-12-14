import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv, type Plugin } from 'vite'

function contentSecurityPolicy(apiUrl: string): Plugin {
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    `connect-src ${new URL(apiUrl).origin}`,
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
  ].join('; ')

  // Only on build: the dev server injects an inline script for hot reload.
  return {
    name: 'content-security-policy',
    apply: 'build',
    transformIndexHtml: () => [
      {
        tag: 'meta',
        attrs: { 'http-equiv': 'Content-Security-Policy', content: policy },
        injectTo: 'head-prepend',
      },
    ],
  }
}

export default defineConfig(({ mode }) => {
  const apiUrl = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL
  if (!apiUrl && mode !== 'test') {
    throw new Error('VITE_API_URL is not set. Copy frontend/.env.example to frontend/.env.')
  }

  return {
    plugins: [react(), tailwindcss(), ...(apiUrl ? [contentSecurityPolicy(apiUrl)] : [])],
    server: { port: 5500, strictPort: true },
    preview: { port: 5500, strictPort: true },
  }
})
