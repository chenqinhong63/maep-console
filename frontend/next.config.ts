import type { NextConfig } from "next";

const ghPages = process.env.GITHUB_PAGES === "true";

const nextConfig: NextConfig = {
  // Docker image uses standalone; GitHub Pages uses static export.
  output: ghPages ? "export" : "standalone",
  ...(ghPages
    ? {
        basePath: "/maep-console",
        assetPrefix: "/maep-console",
        trailingSlash: true,
        images: { unoptimized: true },
      }
    : {}),
};

export default nextConfig;
