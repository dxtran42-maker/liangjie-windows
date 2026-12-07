import { useState } from "react";

export type ScreenId =
  | "today" | "course" | "review" | "learn" | "pronounce"
  | "write" | "read" | "tests" | "progress" | "settings" | "session" | "talk";

interface NavEntry { id: ScreenId; label: string; hanzi: string }

/** Order and labels from the approved plan's "What the app does" table. */
export const NAV: NavEntry[] = [
  { id: "today", label: "Today", hanzi: "今" },
  { id: "course", label: "Course", hanzi: "路" },
  { id: "review", label: "Review", hanzi: "温" },
  { id: "learn", label: "Learn", hanzi: "学" },
  { id: "pronounce", label: "Pronounce", hanzi: "声" },
  { id: "talk", label: "Talk", hanzi: "谈" },
  { id: "write", label: "Write", hanzi: "写" },
  { id: "read", label: "Read", hanzi: "读" },
  { id: "tests", label: "Tests", hanzi: "考" },
  { id: "progress", label: "Progress", hanzi: "进" },
];

const SETTINGS: NavEntry = { id: "settings", label: "Settings", hanzi: "设" };

interface SidebarProps { current: ScreenId; onSelect: (id: ScreenId) => void }

/** On a phone: these five sit in the tab bar; the rest open from "More". */
export const PHONE_TABS: ScreenId[] = ["today", "review", "learn", "read", "talk"];

export function Sidebar({ current, onSelect }: SidebarProps) {
  return (
    <>
      <DesktopNav current={current} onSelect={onSelect} />
      <PhoneNav current={current} onSelect={onSelect} />
    </>
  );
}

function isCurrent(entry: NavEntry, current: ScreenId): boolean {
  return entry.id === current || (entry.id === "today" && current === "session");
}

function DesktopNav({ current, onSelect }: SidebarProps) {
  const item = (entry: NavEntry) => (
    <button
      key={entry.id}
      type="button"
      className="nav-item"
      aria-current={isCurrent(entry, current) ? "page" : undefined}
      onClick={() => onSelect(entry.id)}
    >
      <span className="nav-hanzi" aria-hidden="true">{entry.hanzi}</span>
      {entry.label}
    </button>
  );

  return (
    <nav className="sidebar" aria-label="Main">
      <div className="brand">
        <span className="brand-seal" aria-hidden="true">良</span>
        <span className="brand-name">LiangJie</span>
      </div>
      {NAV.map(item)}
      <div className="nav-spacer" />
      {item(SETTINGS)}
    </nav>
  );
}

/** The phone's tab bar (shown by CSS on narrow screens instead of the sidebar). */
function PhoneNav({ current, onSelect }: SidebarProps) {
  const [open, setOpen] = useState(false);
  const tabs = NAV.filter((entry) => PHONE_TABS.includes(entry.id));
  const more = [...NAV.filter((entry) => !PHONE_TABS.includes(entry.id)), SETTINGS];
  const moreCurrent = more.some((entry) => isCurrent(entry, current));
  const choose = (id: ScreenId) => {
    setOpen(false);
    onSelect(id);
  };
  return (
    <>
      {open && (
        <div className="more-sheet" role="dialog" aria-label="More">
          <button type="button" className="more-backdrop" aria-label="Close" onClick={() => setOpen(false)} />
          <div className="more-panel">
            {more.map((entry) => (
              <button key={entry.id} type="button" className="more-item" aria-current={isCurrent(entry, current) ? "page" : undefined}
                onClick={() => choose(entry.id)}>
                <span className="nav-hanzi" aria-hidden="true">{entry.hanzi}</span>
                {entry.label}
              </button>
            ))}
          </div>
        </div>
      )}
      <nav className="tabbar" aria-label="Main">
        {tabs.map((entry) => (
          <button key={entry.id} type="button" className="tab" aria-current={isCurrent(entry, current) ? "page" : undefined}
            onClick={() => choose(entry.id)}>
            <span className="tab-hanzi" aria-hidden="true">{entry.hanzi}</span>
            <span className="tab-label">{entry.label}</span>
          </button>
        ))}
        <button type="button" className="tab" aria-expanded={open} aria-current={moreCurrent ? "page" : undefined}
          onClick={() => setOpen((o) => !o)}>
          <span className="tab-hanzi" aria-hidden="true">多</span>
          <span className="tab-label">More</span>
        </button>
      </nav>
    </>
  );
}
