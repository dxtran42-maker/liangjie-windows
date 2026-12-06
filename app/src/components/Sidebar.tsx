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

export function Sidebar({ current, onSelect }: SidebarProps) {
  const item = (entry: NavEntry) => (
    <button
      key={entry.id}
      type="button"
      className="nav-item"
      aria-current={entry.id === current || (entry.id === "today" && current === "session") ? "page" : undefined}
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
