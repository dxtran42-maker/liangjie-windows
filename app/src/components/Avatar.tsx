/**
 * Lín lǎoshī (林老师), the female tutor. Flat ink-and-paper style to match the
 * app. Moods: calm (default), happy (after a good answer), thinking, speaking
 * (mouth moves while audio plays).
 *
 * Spec rule 3 (locked baselines): Viet approved this look on 2026-12-06, so it
 * is locked. Avatar.lock.test.ts fails if this file changes; change it only
 * when Viet asks, then update the fingerprint in that test.
 */
export type AvatarMood = "calm" | "happy" | "thinking" | "speaking";

const SIZES = { small: 64, medium: 96, large: 132 } as const;

export function Avatar({ mood = "calm", size = "medium", label = "Lín lǎoshī, your tutor" }: {
  mood?: AvatarMood;
  size?: keyof typeof SIZES;
  label?: string;
}) {
  const px = SIZES[size];
  const happy = mood === "happy";
  return (
    <svg className="avatar" data-mood={mood} width={px} height={px} viewBox="0 0 120 120" role="img" aria-label={label}>
      <circle cx="60" cy="60" r="58" fill="var(--avatar-bg)" stroke="var(--ink-faint)" strokeWidth="2" />
      <clipPath id="avatar-clip"><circle cx="60" cy="60" r="57" /></clipPath>
      <g clipPath="url(#avatar-clip)">
        {/* Back hair and bun */}
        <path d="M44 30 L77 13" stroke="#c23b22" strokeWidth="3" strokeLinecap="round" />
        <circle cx="60" cy="21" r="13" fill="#1f1d1b" />
        <circle cx="78" cy="12.5" r="3.2" fill="#b8962e" />
        <path d="M32 64 Q30 31 60 30 Q90 31 88 64 Q89 79 81 86 L39 86 Q31 79 32 64 Z" fill="#1f1d1b" />
        {/* Neck and top with a mandarin collar */}
        <rect x="52" y="76" width="16" height="14" fill="#efc6a8" />
        <path d="M22 122 Q24 92 60 88 Q96 92 98 122 Z" fill="#3e8e7e" />
        <path d="M48 88 Q60 96 72 88 L72 84 Q60 90 48 84 Z" fill="#c23b22" />
        <path d="M60 92 L60 122" stroke="#2f6f63" strokeWidth="1.5" />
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
          <ellipse className="avatar-mouth-talk" cx="60" cy="73" rx="4" ry="3" fill="#9c3a2a" />
        ) : (
          <path d={happy ? "M53 71 Q60 78 67 71" : mood === "thinking" ? "M55 73 L64 72" : "M54 72 Q60 76 66 72"}
            stroke="#9c3a2a" strokeWidth="2.2" fill={happy ? "#9c3a2a" : "none"} strokeLinecap="round" />
        )}
      </g>
    </svg>
  );
}

/** The tutor with a short line of speech beside her. */
export function TutorSays({ mood, size, children }: { mood?: AvatarMood; size?: "small" | "medium" | "large"; children: React.ReactNode }) {
  return (
    <div className="tutor">
      <Avatar mood={mood} size={size} />
      <p className="tutor-bubble" aria-live="polite">{children}</p>
    </div>
  );
}
