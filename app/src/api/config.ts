/**
 * Which build this is. The desktop app (Tauri) talks to the server on this PC;
 * the phone app (`npm run build:web`, served by the cloud server) talks to the
 * server it was loaded from.
 */
export const IS_WEB: boolean = import.meta.env.VITE_PLATFORM === "web";

/** Where the LiangJie server listens. Matches the server's default port on the PC. */
export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? (IS_WEB ? "/v1" : "http://127.0.0.1:8765/v1");

/** Requests that take longer than this are treated as a network failure. */
export const REQUEST_TIMEOUT_MS = 10_000;

/** In the phone app the sign-in lives in an HttpOnly cookie; this stands in for the token. */
export const WEB_TOKEN = "cookie";
