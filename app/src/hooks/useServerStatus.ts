import { useCallback, useEffect, useState } from "react";
import { isApiError } from "../api/errors";
import { getHealth, type Health } from "../services/healthService";

export type ServerStatus =
  | { state: "checking" }
  | { state: "online"; health: Health }
  | { state: "offline"; message: string };

/**
 * View model for the server status banner: checks the server on start and
 * every 30 seconds, and exposes a manual retry.
 */
export function useServerStatus(pollMs = 30_000) {
  const [status, setStatus] = useState<ServerStatus>({ state: "checking" });

  const check = useCallback(async () => {
    try {
      const health = await getHealth();
      setStatus({ state: "online", health });
    } catch (error) {
      setStatus({
        state: "offline",
        message: isApiError(error) ? error.message : "Unexpected error while checking the server.",
      });
    }
  }, []);

  useEffect(() => {
    void check();
    const timer = setInterval(() => void check(), pollMs);
    return () => clearInterval(timer);
  }, [check, pollMs]);

  return { status, retry: check };
}
