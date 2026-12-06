/**
 * Lín lǎoshī (林老师), the female tutor. Flat ink-and-paper style to match the
 * app. Moods: calm (default), happy (after a good answer), thinking, speaking
 * (mouth moves while audio plays).
 *
 * Motion: her mouth follows the loudness of the real voice (voiceLevel), her
 * head breathes, nods when happy and tilts when thinking, and she can wave or
 * point. The drawing itself is unchanged from the approved look.
 *
 * Spec rule 3 (locked baselines): Viet approved this look on 2026-12-06, so it
 * is locked. Avatar.lock.test.ts fails if this file changes; change it only
 * when Viet asks, then update the fingerprint in that test.
 */
import { useEffect, useRef } from "react";
import { onVoiceLevel } from "../services/voiceLevel";

export type AvatarMood = "calm" | "happy" | "thinking" | "speaking";
/** wave: a greeting. point: "look at this" (a correction or a new word). */
export type AvatarGesture = "wave" | "point";

const SIZES = { small: 64, medium: 96, large: 132 } as const;

export function Avatar({ mood = "calm", size = "medium", gesture, label = "Lín lǎoshī, your tutor" }: {
  mood?: AvatarMood;
  size?: keyof typeof SIZES;
  gesture?: AvatarGesture;
  label?: string;
}) {
  const px = SIZES[size];
  const happy = mood === "happy";
  const mouth = useRef<SVGEllipseElement>(null);

  // Lip-sync: while she speaks, the mouth opens as wide as the voice is loud.
  useEffect(() => {
    if (mood !== "speaking") return;
    return onVoiceLevel((level) => {
      const el = mouth.current;
      if (!el) return;
      if (level > 0) el.dataset.live = "1";
      if (!el.dataset.live) return;
      el.setAttribute("ry", (0.8 + level * 4.6).toFixed(2));
      el.setAttribute("rx", (3.6 + level * 1.2).toFixed(2));
    });
  }, [mood]);

  return (
    <svg className="avatar" data-mood={mood} data-gesture={gesture} width={px} height={px} viewBox="0 0 120 120" role="img" aria-label={label}>
      <circle cx="60" cy="60" r="58" fill="var(--avatar-bg)" stroke="var(--ink-faint)" strokeWidth="2" />
      <clipPath id="avatar-clip"><circle cx="60" cy="60" r="57" /></clipPath>
      <g clipPath="url(#avatar-clip)">
      <g className="avatar-body">
        <g className="avatar-head">
        {/* Back hair and bun */}
        <path d="M44 30 L77 13" stroke="#c23b22" strokeWidth="3" strokeLinecap="round" />
        <circle cx="60" cy="21" r="13" fill="#1f1d1b" />
        <circle cx="78" cy="12.5" r="3.2" fill="#b8962e" />
        <path d="M32 64 Q30 31 60 30 Q90 31 88 64 Q89 79 81 86 L39 86 Q31 79 32 64 Z" fill="#1f1d1b" />
        </g>
        {/* Neck and top with a mandarin collar */}
        <rect x="52" y="76" width="16" height="14" fill="#efc6a8" />
        <path d="M22 122 Q24 92 60 88 Q96 92 98 122 Z" fill="#3e8e7e" />
        <path d="M48 88 Q60 96 72 88 L72 84 Q60 90 48 84 Z" fill="#c23b22" />
        <path d="M60 92 L60 122" stroke="#2f6f63" strokeWidth="1.5" />
        {/* Raised arm, only for a gesture */}
        {gesture && (
          <g className="avatar-arm">
            <path d="M86 122 Q88 104 94 94 L101 97 Q97 108 98 122 Z" fill="#3e8e7e" />
            <path d="M93 95 L101 98" stroke="#c23b22" strokeWidth="2" strokeLinecap="round" />
            <ellipse cx="98" cy="90" rx="4.6" ry="5.4" fill="#efc6a8" />
            {gesture === "point" && <path d="M100 87 L106 82" stroke="#efc6a8" strokeWidth="2.6" strokeLinecap="round" />}
          </g>
        )}
        <g className="avatar-head">
        {/* Face */}
        <ellipse cx="60" cy="58" rx="22" ry="25" fill="#f3d6bf" />
        {/* Fringe */}
        <path d="M37 54 Q40 32 62 33 Q80 34 83 52 Q72 42 60 44 Q46 44 37 54 Z" fill="#1f1d1b" />
        {/* Eyes */}
        {happy ? (
          <g stroke="#1f1d1b" strokeWidth="2.2" fill="none" strokeLinecap="round">
            <path d="M47 60 Q51 56 55 60" />
            <path d="M65 60 Q69 56 73 60" />
          </g>
        ) : (
          <g className="avatar-eyes" fill="#1f1d1b">
            <ellipse cx="51" cy="60" rx="2.6" ry={mood === "thinking" ? 2 : 3} />
            <ellipse cx="69" cy="60" rx="2.6" ry={mood === "thinking" ? 2 : 3} />
          </g>
        )}
        {/* Brows */}
        <g stroke="#1f1d1b" strokeWidth="1.6" strokeLinecap="round" fill="none">
          <path d={mood === "thinking" ? "M46 53 Q51 50 56 52" : "M46 54 Q51 52 56 54"} />
          <path d="M64 54 Q69 52 74 54" />
        </g>
        {/* Cheeks */}
        <circle cx="46" cy="68" r="3.5" fill="#e8a593" opacity="0.6" />
        <circle cx="74" cy="68" r="3.5" fill="#e8a593" opacity="0.6" />
        {/* Mouth */}
        {mood === "speaking" ? (
          <ellipse ref={mouth} className="avatar-mouth-talk" cx="60" cy="73" rx="4" ry="3" fill="#9c3a2a" />
        ) : (
          <path d={happy ? "M53 71 Q60 78 67 71" : mood === "thinking" ? "M55 73 L64 72" : "M54 72 Q60 76 66 72"}
            stroke="#9c3a2a" strokeWidth="2.2" fill={happy ? "#9c3a2a" : "none"} strokeLinecap="round" />
        )}
        </g>
      </g>
      </g>
    </svg>
  );
}

/** The tutor with a short line of speech beside her. */
export function TutorSays({ mood, size, gesture, children }: {
  mood?: AvatarMood;
  size?: "small" | "medium" | "large";
  gesture?: AvatarGesture;
  children: React.ReactNode;
}) {
  return (
    <div className="tutor">
      <Avatar mood={mood} size={size} gesture={gesture} />
      <p className="tutor-bubble" aria-live="polite">{children}</p>
    </div>
  );
}
