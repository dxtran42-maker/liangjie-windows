/**
 * W0 preview of the Today screen layout. The blocks and week shown here are
 * static examples from the study plan (Level 1, week 7); W3 wires them to the
 * curriculum and session data.
 */
const BLOCKS = [
  { name: "Review", minutes: 10 },
  { name: "New", minutes: 10 },
  { name: "Listen", minutes: 10 },
  { name: "Speak", minutes: 10 },
  { name: "Write", minutes: 5 },
];

export function TodayScreen({ serverOnline }: { serverOnline: boolean }) {
  return (
    <section aria-labelledby="today-title">
      <p className="eyebrow" id="today-title">Level 1 · Week 7 · Food and drink</p>
      <div className="hero">
        <p className="hero-hanzi" lang="zh-Hans">吃 喝</p>
        <span className="hero-gloss">chī, hē: this week's key words</span>
      </div>
      <div className="blocks">
        {BLOCKS.map((block, index) => (
          <div className="block" key={block.name} data-current={index === 0}>
            <div className="block-name">{block.name}</div>
            <div className="block-min">{block.minutes} min</div>
          </div>
        ))}
      </div>
      <div className="brush-bar" aria-hidden="true">
        <div className="brush-bar-fill" style={{ width: "0%" }} />
      </div>
      <div className="start-row">
        <button type="button" className="start" disabled>
          Start session
        </button>
        <span className="start-note">
          {serverOnline
            ? "The daily session arrives in W3. This is a layout preview."
            : "Start the server to begin."}
        </span>
      </div>
    </section>
  );
}
