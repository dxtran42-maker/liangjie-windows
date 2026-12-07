/** View model for a conversation with Lín lǎoshī: start, say (typed or spoken), and her voice. */
import { useCallback, useEffect, useRef, useState } from "react";
import { friendlyMessage } from "../api/errors";
import { needsKey } from "../services/aiService";
import { speak, stopSpeaking } from "../services/audioService";
import { sayAudio, sayText, startConversation, type Conversation } from "../services/chatService";

export type ConversationState = "idle" | "starting" | "waiting" | "ready" | "no-key";

export function useConversation() {
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [state, setState] = useState<ConversationState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const live = useRef(true);

  useEffect(() => () => { live.current = false; stopSpeaking(); }, []);

  const voice = useCallback(async (text: string) => {
    setSpeaking(true);
    await speak(text);
    if (live.current) setSpeaking(false);
  }, []);

  const receive = useCallback((next: Conversation) => {
    setConversation(next);
    setState("ready");
    const last = next.lines[next.lines.length - 1];
    if (autoSpeak && last?.role === "tutor") void voice(last.chinese);
  }, [autoSpeak, voice]);

  const fail = useCallback((caught: unknown, fallback: ConversationState) => {
    // No AI set up at the start: offer the role-play instead. Mid-conversation (for example a
    // recording the local model can't hear), keep the conversation and say why.
    if (needsKey(caught) && fallback === "idle") {
      setError(friendlyMessage(caught));
      setState("no-key");
      return;
    }
    setError(friendlyMessage(caught));
    setState(fallback);
  }, []);

  const start = useCallback(async (topic: string) => {
    setError(null);
    setState("starting");
    try {
      receive(await startConversation(topic));
    } catch (caught) {
      fail(caught, "idle");
    }
  }, [receive, fail]);

  const say = useCallback(async (input: { text?: string; clip?: Blob }) => {
    if (!conversation) return;
    setError(null);
    setState("waiting");
    stopSpeaking();
    try {
      receive(input.clip ? await sayAudio(conversation.id, input.clip) : await sayText(conversation.id, input.text ?? ""));
    } catch (caught) {
      fail(caught, "ready");
    }
  }, [conversation, receive, fail]);

  const reset = useCallback(() => {
    stopSpeaking();
    setConversation(null);
    setState("idle");
    setError(null);
  }, []);

  return { conversation, state, error, speaking, autoSpeak, setAutoSpeak, start, say, reset, voice };
}
