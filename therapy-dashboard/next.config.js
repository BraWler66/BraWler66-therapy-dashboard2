// The website passes /backend on to the Python server, so other people need only this one address.
const BACKEND = (process.env.BACKEND_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

/** @type {import('next').NextConfig} */
module.exports = {
  reactStrictMode: true,
  experimental: { proxyTimeout: 300_000 }, // the analysis can take a few minutes
  async rewrites() {
    return [
      { source: '/backend/:path*', destination: `${BACKEND}/:path*` },
      { source: '/game', destination: '/game/index.html' },
    ];
  },
  async headers() {
    const type = { js: 'application/javascript', wasm: 'application/wasm', data: 'application/octet-stream' };
    return Object.entries(type).map(([end, value]) => ({
      source: `/game/Build/:file(.*\\.${end}\\.br)`,
      headers: [
        { key: 'Content-Encoding', value: 'br' },
        { key: 'Content-Type', value },
        { key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }, // named by their contents
      ],
    }));
  },
};
