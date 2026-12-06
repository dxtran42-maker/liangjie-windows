/**
 * Every failure the API client can produce. Screens and services only ever see
 * these three kinds, so they can show a precise message for each.
 */
export type ApiError = NetworkError | HttpStatusError | DecodingError;

/** The server could not be reached, or the request timed out. */
export class NetworkError extends Error {
  readonly kind = "network" as const;
  constructor(message: string, readonly cause?: unknown) {
    super(message);
    this.name = "NetworkError";
  }
}

/** The server answered with a status outside 200–299. */
export class HttpStatusError extends Error {
  readonly kind = "http-status" as const;
  constructor(
    readonly status: number,
    readonly detail: string,
    readonly path: string,
  ) {
    super(`Server returned ${status} for ${path}: ${detail}`);
    this.name = "HttpStatusError";
  }
}

/** The server answered 2xx, but the body did not match the expected shape. */
export class DecodingError extends Error {
  readonly kind = "decoding" as const;
  constructor(
    readonly path: string,
    /** One entry per field that failed, e.g. "time: Invalid ISO datetime". */
    readonly issues: string[],
  ) {
    super(`Could not read the response from ${path}: ${issues.join("; ")}`);
    this.name = "DecodingError";
  }
}

export function isApiError(error: unknown): error is ApiError {
  return (
    error instanceof NetworkError ||
    error instanceof HttpStatusError ||
    error instanceof DecodingError
  );
}

/** A sentence for the learner: the server's own wording where it gave one. */
export function friendlyMessage(error: unknown): string {
  if (error instanceof HttpStatusError) {
    if (error.status === 422) return "Some of the details are not valid. Check them and try again.";
    // 502 and 503 carry a specific reason (for example, the AI service can't be reached).
    if (error.status >= 500 && !((error.status === 502 || error.status === 503) && error.detail)) return "The server hit a problem. Try again in a moment.";
    return error.detail;
  }
  if (error instanceof NetworkError) return "Can't reach the LiangJie server. Is it running?";
  if (error instanceof DecodingError) return "The server sent something the app didn't expect. Update both and try again.";
  return error instanceof Error ? error.message : String(error);
}
