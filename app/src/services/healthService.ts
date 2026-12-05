import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

export const healthSchema = z.object({
  status: z.literal("ok"),
  version: z.string(),
  database: z.enum(["ok", "error"]),
  server_time: isoDateTime,
});

export type Health = z.output<typeof healthSchema>;

/** Asks the local server whether it and its database are up. */
export function getHealth(): Promise<Health> {
  return apiRequest("/health", { schema: healthSchema, timeoutMs: 3_000 });
}
