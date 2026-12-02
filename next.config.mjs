// Locally the Python API runs on its own (`python3 server.py`); on Vercel the files in api/ serve the same paths.
const dev = process.env.NODE_ENV === "development";

export default {
  async rewrites() {
    return dev ? [{ source: "/api/:path*", destination: "http://127.0.0.1:8765/api/:path*" }] : [];
  },
};
