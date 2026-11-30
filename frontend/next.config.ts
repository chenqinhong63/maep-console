import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Required for docker/Dockerfile.web (copy .next/standalone).
  output: "standalone",
};

export default nextConfig;
