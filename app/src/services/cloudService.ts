import { z } from "zod";
import { apiRequest, apiRequestBinary } from "../api/client";
import { isoDateTime } from "../api/schemas";

/** Cloud sync on the PC: the local server talks to the cloud server; the app only asks it to. */
const statusSchema = z.object({
  available: z.boolean(),
  connected: z.boolean(),
  url: z.string(),
  last_sync_at: isoDateTime.nullable(),
  last_error: z.string(),
  waiting: z.number().int(),
});

export type CloudStatus = z.output<typeof statusSchema>;

// The free cloud server can take about a minute to wake up, so these allow two.
const SLOW = 120_000;

export const getCloudStatus = () => apiRequest("/cloud", { schema: statusSchema });

export const connectCloud = (url: string, password: string, setupCode?: string) =>
  apiRequest("/cloud", {
    method: "POST",
    body: { url: normaliseCloudUrl(url), password, setup_code: setupCode?.trim() || null },
    schema: statusSchema,
    timeoutMs: SLOW,
  });

export const syncNow = () => apiRequest("/cloud/sync", { method: "POST", schema: statusSchema, timeoutMs: SLOW });

export const disconnectCloud = () => apiRequest("/cloud", { method: "DELETE", schema: z.null() });

/** "liangjie.onrender.com/" -> "https://liangjie.onrender.com" */
export function normaliseCloudUrl(input: string): string {
  let url = input.trim().replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
  return url;
}

/** "2 minutes ago", "just now", for the last sync time. */
export function sinceText(when: Date | null, now: Date = new Date()): string {
  if (!when) return "never";
  const seconds = Math.max(0, Math.round((now.getTime() - when.getTime()) / 1000));
  if (seconds < 45) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? "" : "s"} ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? "" : "s"} ago`;
  return when.toLocaleString();
}

/** Everything this learner has done, as a JSON file the browser saves (phone app). */
export async function downloadMyData(): Promise<void> {
  const blob = await apiRequestBinary("/export", { expectType: "application/json", timeoutMs: 120_000 });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `liangjie-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
