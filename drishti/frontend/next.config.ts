import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export",
  // Catalyst Web Hosting serves the client under the /app/ path, but a static
  // export references _next assets with root-absolute paths (/_next/...), which
  // 404 there. assetPrefix rewrites them to /app/_next/... so CSS + JS load.
  assetPrefix: "/app",
  images: { unoptimized: true },
};

export default nextConfig;
