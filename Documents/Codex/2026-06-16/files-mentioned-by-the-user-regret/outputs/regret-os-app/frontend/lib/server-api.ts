import type { NextRequest } from "next/server";

export function getBackendApiUrl(request: NextRequest): string {
  const configured = process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL;
  if (configured?.startsWith("http://") || configured?.startsWith("https://")) {
    return configured.replace(/\/$/, "");
  }

  if (process.env.VERCEL_URL) {
    return `https://${process.env.VERCEL_URL}/api/backend`;
  }

  if (configured?.startsWith("/")) {
    return `${request.nextUrl.origin}${configured}`.replace(/\/$/, "");
  }

  return "http://127.0.0.1:8001";
}
