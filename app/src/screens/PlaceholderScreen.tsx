const ARRIVES: Record<string, string> = {
  Course: "W3", Review: "W2", Learn: "W2 and W4", Pronounce: "W4",
  Write: "W2 and W4", Read: "W2", Tests: "W5", Progress: "W3", Settings: "W1",
};

export function PlaceholderScreen({ title }: { title: string }) {
  return (
    <section className="placeholder">
      <h1>{title}</h1>
      <p>This screen is built in {ARRIVES[title] ?? "a later milestone"}.</p>
    </section>
  );
}
