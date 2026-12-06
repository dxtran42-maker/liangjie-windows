import { useCallback, useEffect, useMemo, useState } from "react";
import { friendlyMessage } from "../api/errors";

export type Loadable<T> =
  | { state: "loading" }
  | { state: "ready"; data: T }
  | { state: "error"; message: string };

/** Runs a service call when its inputs change and tracks loading and errors. */
export function useApi<T>(load: () => Promise<T>, deps: unknown[]): Loadable<T> & { reload: () => void } {
  const [result, setResult] = useState<Loadable<T>>({ state: "loading" });
  const [tick, setTick] = useState(0);
  const run = useCallback(load, deps);

  useEffect(() => {
    let cancelled = false;
    setResult({ state: "loading" });
    run().then(
      (data) => !cancelled && setResult({ state: "ready", data }),
      (error: unknown) =>
        !cancelled && setResult({ state: "error", message: friendlyMessage(error) }),
    );
    return () => {
      cancelled = true;
    };
  }, [run, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  // Same object until the result changes, so callers can use it in effect dependencies.
  return useMemo(() => ({ ...result, reload }), [result, reload]);
}
