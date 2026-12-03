import path from 'node:path';
import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  basePath: '/warmdoor',
  images: { unoptimized: true },
  outputFileTracingRoot: path.join(__dirname),
  async redirects() {
    return [
      {
        source: '/',
        destination: '/warmdoor',
        basePath: false,
        permanent: false,
      },
    ];
  },
};

export default nextConfig;
