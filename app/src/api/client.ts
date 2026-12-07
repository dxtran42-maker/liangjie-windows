/**
 * The one and only way the app talks to the LiangJie server (spec rule 2:
 * centralised networking). Services call `apiRequest`; screens and hooks never
 * call fetch directly. A test in this folder enforces that.
 *
 * Every response is checked in three steps:
 *   1. the request reached the server (otherwise NetworkError),
 *   2. the status is 200–299 (otherwise HttpStatusError),
 *   3. the JSON body matches the given schema (otherwise DecodingError).
 */
import type { z } from "zod";
import { API_BASE_URL, IS_WEB, REQUEST_TIMEOUT_MS, WEB_TOKEN } from "./config";
import { DecodingError, HttpStatusError, NetworkError } from "./errors";

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

export interface RequestOptions<S extends z.ZodType> {
  method?: HttpMethod;
  /** Sent as JSON when present. */
  body?: unknown;
  /** Shape the response must have; it is decoded and returned. */
  schema: S;
  /** Overrides the default timeout for slow endpoints such as TTS. */
  timeoutMs?: number;
}

type FetchLike = typeof fetch;

let fetchImpl: FetchLike = (...args) => fetch(...args);
let tokenProvider: () => string | null = () => null;

/** Tests swap in a fake fetch here. */
export function setFetchImplementation(impl: FetchLike): void {
  fetchImpl = impl;
}

/** Login (W1) registers a provider so every request carries the bearer token. */
export function setTokenProvider(provider: () => string | null): void {
  tokenProvider = provider;
}

export async function apiRequest<S extends z.ZodType>(
  path: string,
  options: RequestOptions<S>,
): Promise<z.output<S>> {
  const { schema } = options;
  const response = await send(path, options, "application/json");

  let json: unknown = null;
  if (response.status !== 204) {
    try {
      json = await response.json();
    } catch {
      throw new DecodingError(path, ["body: not valid JSON"]);
    }
  }

  const result = schema.safeParse(json);
  if (!result.success) {
    throw new DecodingError(
      path,
      result.error.issues.map((issue) => {
        const field = issue.path.length > 0 ? issue.path.join(".") : "body";
        return `${field}: ${issue.message}`;
      }),
    );
  }
  return result.data;
}

/**
 * Binary downloads such as audio. Same network and status checks as
 * apiRequest; the body must have the expected content type.
 */
export async function apiRequestBinary(
  path: string,
  options: { expectType: string; timeoutMs?: number },
): Promise<Blob> {
  const response = await send(path, { timeoutMs: options.timeoutMs }, options.expectType);
  const type = response.headers.get("Content-Type") ?? "";
  if (!type.startsWith(options.expectType)) {
    throw new DecodingError(path, [`content-type: expected ${options.expectType}, got ${type || "none"}`]);
  }
  return response.blob();
}

async function send(
  path: string,
  options: { method?: HttpMethod; body?: unknown; timeoutMs?: number },
  accept: string,
): Promise<Response> {
  const { method = "GET", body, timeoutMs = REQUEST_TIMEOUT_MS } = options;
  const headers: Record<string, string> = { Accept: accept };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = tokenProvider();
  if (IS_WEB) headers["X-LiangJie-Web"] = "1"; // lets the cloud server accept the sign-in cookie
  if (token && token !== WEB_TOKEN) headers.Authorization = `Bearer ${token}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let response: Response;
  try {
    response = await fetchImpl(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (cause) {
    const timedOut = controller.signal.aborted;
    throw new NetworkError(
      timedOut
        ? `The server did not answer ${path} within ${timeoutMs / 1000} s.`
        : IS_WEB
          ? `You seem to be offline (${path}). What you do is kept and sent when you are back online.`
          : `Could not reach the LiangJie server for ${path}. Is it running?`,
      cause,
    );
  } finally {
    clearTimeout(timer);
  }

  if (response.status < 200 || response.status > 299) {
    throw new HttpStatusError(response.status, await readErrorDetail(response), path);
  }
  return response;
}

/** FastAPI puts error text in `detail`; fall back to the raw body. */
async function readErrorDetail(response: Response): Promise<string> {
  const text = await response.text().catch(() => "");
  try {
    const parsed: unknown = JSON.parse(text);
    if (parsed && typeof parsed === "object" && "detail" in parsed) {
      const detail = (parsed as { detail: unknown }).detail;
      return typeof detail === "string" ? detail : JSON.stringify(detail);
    }
  } catch {
    // Not JSON: use the text as it is.
  }
  return text || response.statusText || "no detail";
}
