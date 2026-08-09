/** @type {import('next').NextConfig} */
const apiUrl = process.env.DATASHERIFF_API_URL || 'http://localhost:8000'

const nextConfig = {
  async rewrites() {
    if (process.env.DATASHERIFF_DEMO_ONLY === 'true') return []
    return [
      {
        source: '/api/:path*',
        destination: `${apiUrl}/api/:path*`,
      },
    ]
  },
}

export default nextConfig
