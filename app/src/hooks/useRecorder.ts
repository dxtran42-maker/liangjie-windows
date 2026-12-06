/**
 * Records a short clip from the microphone and decodes it to raw samples for
 * the pitch tracker. Also keeps the clip so you can play your own voice back.
 */
import { useCallback, useRef, useState } from "react";

export interface Recording {
  samples: Float32Array;
  sampleRate: number;
  url: string;
  /** The clip as recorded (for sending to the AI tutor). */
  blob: Blob;
}

export type RecorderState = "idle" | "recording" | "processing" | "error";

export function useRecorder(maxSeconds = 2.5) {
  const [state, setState] = useState<RecorderState>("idle");
  const [error, setError] = useState<string | null>(null);
  const stopRef = useRef<(() => void) | null>(null);

  const record = useCallback(async (): Promise<Recording | null> => {
    setError(null);
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch {
      setState("error");
      setError("The microphone isn't available. Check that LiangJie may use it in Windows Settings > Privacy > Microphone.");
      return null;
    }
    setState("recording");
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    const stopped = new Promise<void>((resolve) => { recorder.onstop = () => resolve(); });
    recorder.start();
    const timer = window.setTimeout(() => recorder.state === "recording" && recorder.stop(), maxSeconds * 1000);
    stopRef.current = () => recorder.state === "recording" && recorder.stop();
    await stopped;
    window.clearTimeout(timer);
    stream.getTracks().forEach((t) => t.stop());
    setState("processing");
    try {
      const blob = new Blob(chunks, { type: recorder.mimeType });
      const context = new AudioContext();
      const audio = await context.decodeAudioData(await blob.arrayBuffer());
      await context.close();
      setState("idle");
      return { samples: audio.getChannelData(0), sampleRate: audio.sampleRate, url: URL.createObjectURL(blob), blob };
    } catch {
      setState("error");
      setError("The recording could not be read. Try again.");
      return null;
    }
  }, [maxSeconds]);

  const stop = useCallback(() => stopRef.current?.(), []);

  return { state, error, record, stop };
}
