import type { NextConfig } from "next";

// The browser calls same-origin /api/*; Next proxies to the FastAPI backend (no CORS, one URL to open).
const BACKEND_URL = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
  experimental: { proxyClientMaxBodySize: "200mb" },
  devIndicators: false,
  // Extra hostnames allowed to load dev assets, e.g. your Tailscale name for phone access (see SETUP.md):
  // ALLOWED_DEV_ORIGINS="my-mac.tailnet-1234.ts.net"
  allowedDevOrigins: (process.env.ALLOWED_DEV_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean),
};

export default nextConfig;
