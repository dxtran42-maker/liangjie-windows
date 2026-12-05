import type { ServerStatus } from "../hooks/useServerStatus";

interface Props { status: ServerStatus; onRetry: () => void }

export function ServerStatusBanner({ status, onRetry }: Props) {
  const text =
    status.state === "checking"
      ? "Checking the LiangJie server…"
      : status.state === "online"
        ? `Server online · version ${status.health.version} · database ${status.health.database}`
        : status.message;

  return (
    <div className="status" data-state={status.state} role="status">
      <span className="status-dot" aria-hidden="true" />
      <span>{text}</span>
      {status.state === "offline" && (
        <button type="button" onClick={onRetry}>Retry</button>
      )}
    </div>
  );
}
