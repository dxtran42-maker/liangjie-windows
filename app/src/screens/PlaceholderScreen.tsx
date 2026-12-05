const ARRIVES: Record<string, string> = {
  Tests: "W5",
};

export function PlaceholderScreen({ title }: { title: string }) {
  return (
    <section className="placeholder">
      <h1>{title}</h1>
      <p>This screen is built in {ARRIVES[title] ?? "a later milestone"}.</p>
    </section>
  );
}
