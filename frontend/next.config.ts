import fs from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

// Load global .env from the repository root (d:\ResolveAI\.env)
const rootEnvCandidates = [
  path.resolve(process.cwd(), "..", ".env"),
  path.resolve(process.cwd(), ".env"),
];
const rootEnvPath = rootEnvCandidates.find((p) => fs.existsSync(p));
const injectedEnv: Record<string, string> = {};

if (rootEnvPath) {
  const content = fs.readFileSync(rootEnvPath, "utf-8");
  for (const line of content.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const eqIdx = trimmed.indexOf("=");
    if (eqIdx > 0) {
      const key = trimmed.slice(0, eqIdx).trim();
      let val = trimmed.slice(eqIdx + 1).trim();
      if (
        (val.startsWith('"') && val.endsWith('"')) ||
        (val.startsWith("'") && val.endsWith("'"))
      ) {
        val = val.slice(1, -1);
      }
      if (key.startsWith("NEXT_PUBLIC_")) {
        process.env[key] = val;
        injectedEnv[key] = val;
      }
    }
  }
}

const nextConfig: NextConfig = {
  env: injectedEnv,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    const apiBase = (
      process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1"
    ).replace(/\/+$/, "");
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiBase}/:path*`,
      },
    ];
  },
};

export default nextConfig;
