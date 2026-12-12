/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    // Let the app call /api/* on itself and proxy to the backend — avoids
    // any CORS/URL hardcoding in components.
    return [
      {
        source: "/api/:path*",
        destination: "http://localhost:8000/api/:path*",
      },
    ];
  },
};

module.exports = nextConfig;
