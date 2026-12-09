import type { NextConfig } from "next";

const backend = new URL(process.env.BACKEND_URL ?? "http://127.0.0.1:8000");
if (backend.protocol !== "http:" || !["127.0.0.1", "localhost"].includes(backend.hostname) || backend.username || backend.password || backend.pathname !== "/" || backend.search || backend.hash) {
  throw new Error("BACKEND_URL must be a local HTTP origin");
}
const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend.origin}/api/:path*` }];
  },
};
export default nextConfig;
