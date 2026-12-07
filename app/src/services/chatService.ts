/** Conversation with Lín lǎoshī (server /chat, which asks the model on this PC or Gemini). */
import { z } from "zod";
import { apiRequest } from "../api/client";

const lineSchema = z.object({
  id: z.number().int(),
  role: z.enum(["tutor", "learner"]),
  chinese: z.string(),
  pinyin: z.string(),
  english: z.string(),
  correction: z.string(),
});
const conversationSchema = z.object({ id: z.string(), lines: z.array(lineSchema) });

export type ChatLine = z.output<typeof lineSchema>;
export type Conversation = z.output<typeof conversationSchema>;

// The model on this PC can take a minute on an older processor.
const SLOW = 240_000;

export const startConversation = (topic: string) =>
  apiRequest("/chat", { method: "POST", body: { topic }, schema: conversationSchema, timeoutMs: SLOW });

export const sayText = (conversation: string, text: string) =>
  apiRequest(`/chat/${encodeURIComponent(conversation)}/say`, { method: "POST", body: { text }, schema: conversationSchema, timeoutMs: SLOW });

export async function sayAudio(conversation: string, clip: Blob): Promise<Conversation> {
  const audio_base64 = await blobToBase64(clip);
  return apiRequest(`/chat/${encodeURIComponent(conversation)}/say`, {
    method: "POST",
    body: { audio_base64, audio_mime: clip.type || "audio/webm" },
    schema: conversationSchema,
    timeoutMs: SLOW,
  });
}

export async function blobToBase64(blob: Blob): Promise<string> {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(binary);
}

/** Topics to start a conversation with; the first follows the course week. */
export const TOPICS = [
  { label: "This week's theme", topic: "" },
  { label: "Your day", topic: "the learner's day today" },
  { label: "Food and drink", topic: "food and drink" },
  { label: "Weekend plans", topic: "weekend plans" },
  { label: "Family and friends", topic: "family and friends" },
  { label: "Travel", topic: "travel" },
];
