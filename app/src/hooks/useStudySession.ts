/**
 * The daily session's view model: which block is running, its countdown, and
 * saving time spent (every 15 seconds and whenever the block changes), so
 * closing the app mid-session loses at most a few seconds.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { friendlyMessage } from "../api/errors";
import { firstOpenBlock, startToday, updateBlock, type StudySession } from "../services/studyService";

const SAVE_EVERY_S = 15;

export function useStudySession() {
  const [session, setSession] = useState<StudySession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(0);
  const [elapsed, setElapsed] = useState(0); // seconds in the active block, this visit included
  const [paused, setPaused] = useState(false);
  const lastSaved = useRef(0);

  useEffect(() => {
    startToday().then(
      (s) => {
        setSession(s);
        const index = firstOpenBlock(s.blocks);
        setActive(index);
        setElapsed(s.blocks[index]?.seconds_spent ?? 0);
        lastSaved.current = s.blocks[index]?.seconds_spent ?? 0;
      },
      (e) => setError(friendlyMessage(e)),
    );
  }, []);

  useEffect(() => {
    if (!session || paused) return;
    const timer = window.setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => window.clearInterval(timer);
  }, [session, paused, active]);

  const save = useCallback(
    async (patch: { done?: boolean } = {}, index = active, seconds = elapsed) => {
      if (!session) return;
      try {
        const updated = await updateBlock(session.id, index, { seconds_spent: seconds, ...patch });
        lastSaved.current = seconds;
        setSession(updated);
        return updated;
      } catch (e) {
        setError(friendlyMessage(e));
      }
    },
    [session, active, elapsed],
  );

  useEffect(() => {
    if (session && elapsed - lastSaved.current >= SAVE_EVERY_S) void save();
  }, [elapsed, session, save]);

  const goTo = useCallback(
    async (index: number) => {
      if (!session || index === active) return;
      await save();
      setActive(index);
      setElapsed(session.blocks[index]?.seconds_spent ?? 0);
      lastSaved.current = session.blocks[index]?.seconds_spent ?? 0;
      setPaused(false);
    },
    [session, active, save],
  );

  const finishBlock = useCallback(async () => {
    const updated = await save({ done: true });
    if (!updated) return;
    const next = updated.blocks.findIndex((b, i) => i > active && !b.done);
    const fallback = updated.blocks.findIndex((b) => !b.done);
    const target = next !== -1 ? next : fallback;
    if (target !== -1) {
      setActive(target);
      setElapsed(updated.blocks[target].seconds_spent);
      lastSaved.current = updated.blocks[target].seconds_spent;
    } else {
      setPaused(true);
    }
  }, [save, active]);

  return { session, error, active, elapsed, paused, setPaused, goTo, finishBlock, save };
}
