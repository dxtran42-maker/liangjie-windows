import { useEffect, useState } from "react";

/** The window's width, kept up to date (phone rotation, window resizing). */
export function useViewportWidth(): number {
  const [width, setWidth] = useState(() => (typeof window === "undefined" ? 1280 : window.innerWidth));
  useEffect(() => {
    const update = () => setWidth(window.innerWidth);
    window.addEventListener("resize", update);
    return () => window.removeEventListener("resize", update);
  }, []);
  return width;
}

/** A writing square that fits the screen: 400 px on the PC, the screen's width less margins on a phone. */
export function padSize(viewportWidth: number, preferred = 400): number {
  return Math.max(240, Math.min(preferred, viewportWidth - 40));
}
