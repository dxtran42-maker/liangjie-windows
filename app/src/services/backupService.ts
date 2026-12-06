import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

const backupSchema = z.object({ name: z.string(), size_bytes: z.number().int(), created_at: isoDateTime });
const listSchema = z.object({ folder: z.string(), backups: z.array(backupSchema) });

export type Backup = z.output<typeof backupSchema>;
export type BackupList = z.output<typeof listSchema>;

export const getBackups = () => apiRequest("/backups", { schema: listSchema });
export const createBackup = () => apiRequest("/backups", { method: "POST", schema: backupSchema, timeoutMs: 60_000 });

/** Shows a file in Windows Explorer (desktop app only; does nothing in a plain browser). */
export async function revealInExplorer(path: string): Promise<boolean> {
  try {
    const { revealItemInDir } = await import("@tauri-apps/plugin-opener");
    await revealItemInDir(path);
    return true;
  } catch {
    return false;
  }
}
