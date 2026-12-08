import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

export const studySettingsSchema = z.object({
  current_level: z.number().int().min(1).max(5),
  daily_minutes: z.number().int(),
  pace_weeks: z.union([z.literal(24), z.literal(36)]),
  start_date: z.iso.date().nullable(),
  theme: z.enum(["system", "light", "dark"]),
  avatar_size: z.enum(["small", "medium", "large"]),
  show_traditional: z.boolean(),
  ai_model: z.string().default("gemini-3.6-flash"),
  ai_daily_limit: z.number().int().default(100),
  ai_provider: z.enum(["auto", "local", "gemini"]).default("auto"),
  ai_local_model: z.string().default(""),
});

export const userSchema = z.object({
  id: z.number().int(),
  username: z.string(),
  display_name: z.string(),
  settings: studySettingsSchema,
  created_at: isoDateTime,
});

const tokenSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.literal("bearer"),
  expires_at: isoDateTime,
  user: userSchema,
});

const authStatusSchema = z.object({
  has_users: z.boolean(),
  can_register: z.boolean().default(true),
  cloud: z.boolean().default(false),
});

export type StudySettings = z.output<typeof studySettingsSchema>;
export type User = z.output<typeof userSchema>;
export type SignIn = z.output<typeof tokenSchema>;
export interface UserPatch {
  display_name?: string;
  settings?: Partial<StudySettings>;
}

export const getAuthStatus = () => apiRequest("/auth/status", { schema: authStatusSchema });

export const login = (username: string, password: string) =>
  apiRequest("/auth/login", { method: "POST", body: { username, password }, schema: tokenSchema });

export const register = (username: string, password: string, displayName: string) =>
  apiRequest("/auth/register", {
    method: "POST",
    body: { username, password, display_name: displayName },
    schema: tokenSchema,
  });

/** The phone app: the server clears its sign-in cookie. */
export const logout = () => apiRequest("/auth/logout", { method: "POST", schema: z.null() });

export const refreshToken = () => apiRequest("/auth/refresh", { method: "POST", schema: tokenSchema });

export const getMe = () => apiRequest("/users/me", { schema: userSchema });

export const updateMe = (patch: UserPatch) =>
  apiRequest("/users/me", { method: "PATCH", body: patch, schema: userSchema });

export const changePassword = (currentPassword: string, newPassword: string) =>
  apiRequest("/auth/password", {
    method: "POST",
    body: { current_password: currentPassword, new_password: newPassword },
    schema: z.null(),
  });

/** Days left on a token; refresh when under a week so daily use never signs out. */
export function shouldRefresh(expiresAt: Date, now = new Date()): boolean {
  return expiresAt.getTime() - now.getTime() < 7 * 24 * 3600 * 1000;
}

/** Reads the expiry from a JWT without checking it (the server checks it). */
export function tokenExpiry(token: string): Date | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))) as { exp?: unknown };
    return typeof payload.exp === "number" ? new Date(payload.exp * 1000) : null;
  } catch {
    return null;
  }
}
