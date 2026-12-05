import { useState } from "react";
import { NAV, Sidebar, type ScreenId } from "./components/Sidebar";
import { ServerStatusBanner } from "./components/ServerStatusBanner";
import { useServerStatus } from "./hooks/useServerStatus";
import { PlaceholderScreen } from "./screens/PlaceholderScreen";
import { TodayScreen } from "./screens/TodayScreen";

export default function App() {
  const [screen, setScreen] = useState<ScreenId>("today");
  const { status, retry } = useServerStatus();
  const title = screen === "settings" ? "Settings" : NAV.find((n) => n.id === screen)?.label ?? "";

  return (
    <div className="shell">
      <Sidebar current={screen} onSelect={setScreen} />
      <main className="main">
        <div className="main-inner">
          <ServerStatusBanner status={status} onRetry={() => void retry()} />
          {screen === "today" ? (
            <TodayScreen serverOnline={status.state === "online"} />
          ) : (
            <PlaceholderScreen title={title} />
          )}
        </div>
      </main>
    </div>
  );
}
