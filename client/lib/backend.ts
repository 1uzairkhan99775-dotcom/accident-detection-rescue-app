export const BACKEND_URL = (process.env.NEXT_PUBLIC_BACKEND_URL || "").replace(
  /\/$/,
  ""
);

export function apiUrl(path: string) {
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return BACKEND_URL ? `${BACKEND_URL}${cleanPath}` : cleanPath;
}

export function resolveImageUrl(url?: string) {
  if (!url) return "";
  if (
    url.startsWith("http://127.0.0.1:8080/static/") ||
    url.startsWith("http://localhost:8080/static/")
  ) {
    const rel = url.replace(/^https?:\/\/(127\.0\.0\.1|localhost):8080/, "");
    return BACKEND_URL ? `${BACKEND_URL}${rel}` : rel;
  }
  return url;
}
