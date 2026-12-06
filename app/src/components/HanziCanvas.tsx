/**
 * A 田字格 practice square driven by Hanzi Writer. Modes:
 *   watch  - animates the strokes in order,
 *   trace  - you draw over a grey outline; each stroke is checked,
 *   memory - same check with no outline.
 * Stroke data comes from the server through the central API client.
 */
import HanziWriter from "hanzi-writer";
import { useEffect, useRef } from "react";
import { getStrokes } from "../services/referenceService";

export type WriteMode = "watch" | "trace" | "memory";

export interface StrokeEvent {
  strokeNum: number;
  totalStrokes: number;
  mistakes: number;
  correct: boolean;
}

export function HanziCanvas({ character, mode, size = 360, onStroke, onComplete, resetKey = 0 }: {
  character: string;
  mode: WriteMode;
  size?: number;
  onStroke?: (event: StrokeEvent) => void;
  /** totalMistakes, and the accepted strokes as drawn (points in the 0-1024 character space) for server scoring. */
  onComplete?: (totalMistakes: number, strokes: [number, number][][]) => void;
  resetKey?: number;
}) {
  const host = useRef<HTMLDivElement>(null);
  const callbacks = useRef({ onStroke, onComplete });
  callbacks.current = { onStroke, onComplete };

  useEffect(() => {
    const element = host.current;
    if (!element) return;
    element.innerHTML = "";
    const css = getComputedStyle(document.documentElement);
    const color = (name: string, fallback: string) => css.getPropertyValue(name).trim() || fallback;
    const writer = HanziWriter.create(element, character, {
      width: size,
      height: size,
      padding: size * 0.06,
      showOutline: mode !== "memory",
      showCharacter: false,
      strokeColor: color("--ink", "#1f1d1b"),
      outlineColor: color("--ink-faint", "#d9d2c3"),
      drawingColor: color("--cinnabar", "#c23b22"),
      highlightColor: color("--cinnabar", "#c23b22"),
      radicalColor: null,
      drawingWidth: Math.max(14, size / 22),
      strokeAnimationSpeed: 0.9,
      delayBetweenStrokes: 350,
      charDataLoader: (char, onLoad, onError) => {
        getStrokes(char).then(
          (data) => onLoad({ strokes: data.strokes, medians: data.medians, radStrokes: data.radStrokes ?? undefined }),
          onError,
        );
      },
    });

    let total = 0;
    const drawn: [number, number][][] = [];
    void writer.getCharacterData().then((data) => {
      total = data.strokes.length;
      if (mode === "watch") {
        void writer.loopCharacterAnimation();
      } else {
        void writer.quiz({
          leniency: 1.3, // mouse strokes wobble; order and direction matter most
          showHintAfterMisses: 2,
          acceptBackwardsStrokes: false,
          onCorrectStroke: (s) => {
            drawn[s.strokeNum] = s.drawnPath.points.map((p) => [Math.round(p.x), Math.round(p.y)] as [number, number]);
            callbacks.current.onStroke?.({ strokeNum: s.strokeNum, totalStrokes: total, mistakes: s.mistakesOnStroke, correct: true });
          },
          onMistake: (s) =>
            callbacks.current.onStroke?.({ strokeNum: s.strokeNum, totalStrokes: total, mistakes: s.mistakesOnStroke, correct: false }),
          onComplete: (summary) => callbacks.current.onComplete?.(summary.totalMistakes, Array.from(drawn, (d) => d ?? [])),
        });
      }
    });

    return () => {
      writer.cancelQuiz();
      void writer.pauseAnimation();
      element.innerHTML = "";
    };
  }, [character, mode, size, resetKey]);

  return <div className="tianzige" style={{ width: size, height: size }} ref={host} aria-label={`Writing square for ${character}`} />;
}
