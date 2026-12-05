import { z } from "zod";

/**
 * An ISO 8601 timestamp with an offset and optional fractional seconds
 * (for example 2026-12-05T08:30:00.123456+00:00), decoded into a Date.
 */
export const isoDateTime = z.iso
  .datetime({ offset: true })
  .transform((value) => new Date(value));
