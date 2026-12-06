import { useEffect, useState } from "react";
import { NAV, Sidebar, type ScreenId } from "./components/Sidebar";
import { ServerStatusBanner } from "./components/ServerStatusBanner";
import { useServerStatus } from "./hooks/useServerStatus";
import { SessionProvider, useSession } from "./hooks/useSession";
import { CourseScreen } from "./screens/CourseScreen";
import { LearnScreen } from "./screens/LearnScreen";
import { ProgressScreen } from "./screens/ProgressScreen";
import { PronounceScreen } from "./screens/PronounceScreen";
import { SessionScreen } from "./screens/SessionScreen";
import { PlaceholderScreen } from "./screens/PlaceholderScreen";
import { ReadScreen } from "./screens/ReadScreen";
import { ReviewScreen } from "./screens/ReviewScreen";
import { WriteScreen } from "./screens/WriteScreen";
import { SettingsScreen } from "./screens/SettingsScreen";
import { SignInScreen } from "./screens/SignInScreen";
import { TodayScreen } from "./screens/TodayScreen";

export default function App() {
  return (
    <SessionProvider>
      <Shell />
    </SessionProvider>
  );
}

function Shell() {
  const [screen, setScreen] = useState<ScreenId>("today");
  const { status, retry } = useServerStatus();
  const { state } = useSession();
  const title = screen === "settings" ? "Settings" : screen === "session" ? "Session" : NAV.find((n) => n.id === screen)?.label ?? "";

  // Theme follows the learner's setting; "system" leaves it to Windows.
  const theme = state.status === "signedIn" ? state.user.settings.theme : "system";
  useEffect(() => {
    if (theme === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = theme;
  }, [theme]);

  if (state.status !== "signedIn") {
    return (
      <main className="main main-solo">
        <div className="main-inner">
          <ServerStatusBanner status={status} onRetry={() => void retry()} />
          {state.status === "restoring" ? (
            <p className="muted" role="status">Opening your profile…</p>
          ) : (
            <SignInScreen key={String(state.hasUsers)} hasUsers={state.hasUsers} />
          )}
        </div>
      </main>
    );
  }

  return (
    <div className="shell">
      <Sidebar current={screen} onSelect={setScreen} />
      <main className="main">
        <div className="main-inner">
          <ServerStatusBanner status={status} onRetry={() => void retry()} />
          {screen === "today" ? (
            <TodayScreen serverOnline={status.state === "online"} onNavigate={setScreen} />
          ) : screen === "session" ? (
            <SessionScreen onExit={() => setScreen("today")} />
          ) : screen === "course" ? (
            <CourseScreen />
          ) : screen === "progress" ? (
            <ProgressScreen />
          ) : screen === "review" ? (
            <ReviewScreen onLearn={() => setScreen("learn")} />
          ) : screen === "learn" ? (
            <LearnScreen onReview={() => setScreen("review")} />
          ) : screen === "pronounce" ? (
            <PronounceScreen />
          ) : screen === "read" ? (
            <ReadScreen />
          ) : screen === "write" ? (
            <WriteScreen />
          ) : screen === "settings" ? (
            <SettingsScreen />
          ) : (
            <PlaceholderScreen title={title} />
          )}
        </div>
      </main>
    </div>
  );
}
