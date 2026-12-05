import { afterEach, describe, expect, it } from "vitest";
import { z } from "zod";
import { apiRequest, setFetchImplementation, setTokenProvider } from "./client";
import { DecodingError, HttpStatusError, NetworkError } from "./errors";
import { isoDateTime } from "./schemas";

const schema = z.object({ word: z.string(), seen_at: isoDateTime });

function respond(status: number, body: unknown, capture?: (init?: RequestInit) => void) {
  setFetchImplementation(async (_url, init) => {
    capture?.(init);
    return new Response(typeof body === "string" ? body : JSON.stringify(body), { status });
  });
}

afterEach(() => setTokenProvider(() => null));

describe("apiRequest", () => {
  it("decodes a 2xx body, including fractional ISO 8601 dates", async () => {
    respond(200, { word: "你好", seen_at: "2026-12-05T08:30:00.123456+00:00" });
    const result = await apiRequest("/x", { schema });
    expect(result.word).toBe("你好");
    expect(result.seen_at).toBeInstanceOf(Date);
    expect(result.seen_at.toISOString()).toBe("2026-12-05T08:30:00.123Z");
  });

  it("raises HttpStatusError with FastAPI's detail for non-2xx", async () => {
    respond(404, { detail: "Word not found" });
    const error = await apiRequest("/x", { schema }).catch((e) => e);
    expect(error).toBeInstanceOf(HttpStatusError);
    expect(error.status).toBe(404);
    expect(error.detail).toBe("Word not found");
  });

  it("treats 3xx as an error too", async () => {
    respond(302, "");
    await expect(apiRequest("/x", { schema })).rejects.toBeInstanceOf(HttpStatusError);
  });

  it("raises DecodingError naming each bad field", async () => {
    respond(200, { word: 5, seen_at: "yesterday" });
    const error = await apiRequest("/x", { schema }).catch((e) => e);
    expect(error).toBeInstanceOf(DecodingError);
    expect(error.issues.some((i: string) => i.startsWith("word:"))).toBe(true);
    expect(error.issues.some((i: string) => i.startsWith("seen_at:"))).toBe(true);
  });

  it("raises DecodingError for a body that is not JSON", async () => {
    respond(200, "<html>");
    await expect(apiRequest("/x", { schema })).rejects.toBeInstanceOf(DecodingError);
  });

  it("raises NetworkError when the server cannot be reached", async () => {
    setFetchImplementation(async () => {
      throw new TypeError("Failed to fetch");
    });
    await expect(apiRequest("/x", { schema })).rejects.toBeInstanceOf(NetworkError);
  });

  it("sends JSON bodies and the bearer token", async () => {
    let init: RequestInit | undefined;
    respond(200, { word: "好", seen_at: "2026-12-05T08:30:00Z" }, (i) => (init = i));
    setTokenProvider(() => "abc");
    await apiRequest("/x", { method: "POST", body: { a: 1 }, schema });
    const headers = init?.headers as Record<string, string>;
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe('{"a":1}');
    expect(headers["Content-Type"]).toBe("application/json");
    expect(headers.Authorization).toBe("Bearer abc");
  });
});

describe("apiRequestBinary", () => {
  it("returns the body for the expected type and rejects others", async () => {
    const { apiRequestBinary } = await import("./client");
    setFetchImplementation(async () => new Response(new Uint8Array([73, 68, 51]), { status: 200, headers: { "Content-Type": "audio/mpeg" } }));
    const blob = await apiRequestBinary("/tts", { expectType: "audio/mpeg" });
    expect(blob.size).toBe(3);

    setFetchImplementation(async () => Response.json({ oops: true }));
    await expect(apiRequestBinary("/tts", { expectType: "audio/mpeg" })).rejects.toBeInstanceOf(DecodingError);

    setFetchImplementation(async () => Response.json({ detail: "The online voice is not available right now." }, { status: 503 }));
    await expect(apiRequestBinary("/tts", { expectType: "audio/mpeg" })).rejects.toBeInstanceOf(HttpStatusError);
  });
});
