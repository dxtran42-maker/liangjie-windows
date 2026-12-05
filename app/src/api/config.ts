/** Where the local LiangJie server listens. Matches the server's default port. */
export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://127.0.0.1:8765/v1";

/** Requests that take longer than this are treated as a network failure. */
export const REQUEST_TIMEOUT_MS = 10_000;
