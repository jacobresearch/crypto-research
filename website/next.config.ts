import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async redirects() {
    return [
      { source: "/dashboards/ai-value-chain", destination: "/dashboards/ai", permanent: true },
    ];
  },
};

export default nextConfig;
