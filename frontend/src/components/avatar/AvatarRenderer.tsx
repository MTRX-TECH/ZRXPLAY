import React from "react";
import { AvatarConfig } from "../../types";

export const DEFAULT_AVATAR_CONFIG: AvatarConfig = {
  base_character: "base_classic",
  skin_tone: "skin_amber",
  face_shape: "face_oval",
  eyes: "eyes_bright",
  eyebrows: "brows_natural",
  mouth: "mouth_smile",
  hairstyle: "hair_short",
  hair_color: "haircol_obsidian",
  clothing: "cloth_hoodie",
  clothing_color: "clothcol_indigo",
  headwear: "head_none",
  accessories: "acc_none",
  background: "bg_indigo",
  expression: "expr_happy",
};

const SKIN_COLORS: Record<string, string> = {
  skin_porcelain: "#FCE7DC",
  skin_warm: "#F3CFB6",
  skin_amber: "#E0AC7E",
  skin_caramel: "#C48352",
  skin_umber: "#8D5534",
  skin_obsidian: "#5B3624",
};

const HAIR_COLORS: Record<string, string> = {
  haircol_obsidian: "#1E293B",
  haircol_chestnut: "#6B3E26",
  haircol_gold: "#D97706",
  haircol_crimson: "#DC2626",
  haircol_indigo: "#4F46E5",
  haircol_silver: "#CBD5E1",
  haircol_espresso: "#3B2314",
  haircol_copper: "#B45309",
  haircol_emerald: "#10B981",
  haircol_cobalt: "#2563EB",
};

const CLOTH_COLORS: Record<string, string> = {
  clothcol_indigo: "#4F46E5",
  clothcol_emerald: "#059669",
  clothcol_slate: "#334155",
  clothcol_amber: "#D97706",
  clothcol_rose: "#E11D48",
  clothcol_cyan: "#0891B2",
};

const BG_COLORS: Record<string, { fill: string; accent: string } | null> = {
  bg_transparent: null,
  bg_indigo: { fill: "#EEF2FF", accent: "#C7D2FE" },
  bg_emerald: { fill: "#ECFDF5", accent: "#A7F3D0" },
  bg_amber: { fill: "#FFFBEB", accent: "#FDE68A" },
  bg_slate: { fill: "#1E293B", accent: "#334155" },
  bg_rose: { fill: "#FFF1F2", accent: "#FECDD3" },
};

const SHOULDER_WIDTHS: Record<string, number> = {
  base_classic: 68,
  base_athletic: 76,
  base_compact: 58,
  base_broad: 82,
  base_slender: 56,
  base_heroic: 78,
  base_agile: 64,
  base_scholar: 62,
  base_striker: 72,
  base_tactician: 70,
  base_vanguard: 74,
  base_titan: 86,
};

interface AvatarRendererProps {
  config?: AvatarConfig | null;
  size?: number;
  className?: string;
  alt?: string;
  animationState?: "idle" | "correct" | "incorrect" | "victory";
}

export const AvatarRenderer = React.memo(function AvatarRenderer({
  config,
  size = 64,
  className = "",
  alt = "Player Avatar",
  animationState = "idle",
}: AvatarRendererProps) {
  const c = { ...DEFAULT_AVATAR_CONFIG, ...(config || {}) };
  const skin = SKIN_COLORS[c.skin_tone] || SKIN_COLORS.skin_amber;
  const hairCol = HAIR_COLORS[c.hair_color] || HAIR_COLORS.haircol_obsidian;
  const clothCol = CLOTH_COLORS[c.clothing_color] || CLOTH_COLORS.clothcol_indigo;
  const bg = BG_COLORS[c.background];
  const stroke = "#0F172A";

  const animClass =
    animationState === "victory" || animationState === "correct"
      ? "motion-safe:animate-bounce"
      : "";

  const shoulderWidth = SHOULDER_WIDTHS[c.base_character] || 68;
  const shoulderX = 64 - shoulderWidth / 2;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      role="img"
      aria-label={alt}
      className={`shrink-0 select-none ${animClass} ${className}`}
      xmlns="http://www.w3.org/2000/svg"
    >
      {/* Layer 1: Background */}
      {bg && (
        <>
          <rect width="128" height="128" rx="24" fill={bg.fill} />
          <circle cx="64" cy="68" r="46" fill={bg.accent} opacity="0.45" />
        </>
      )}

      {/* Layer 10: Rear Hairstyles */}
      {c.hairstyle === "hair_bob" && (
        <path d="M32 54 C32 24, 96 24, 96 54 L98 86 L30 86 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_long_straight" && (
        <path d="M31 50 C31 20, 97 20, 97 50 L100 104 L28 104 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_long_wavy" && (
        <path d="M30 50 C30 20, 98 20, 98 50 Q104 78 96 104 L32 104 Q24 78 30 50 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_bun" && (
        <circle cx="64" cy="19" r="13" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_twin_buns" && (
        <>
          <circle cx="38" cy="25" r="11" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
          <circle cx="90" cy="25" r="11" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
        </>
      )}
      {c.hairstyle === "hair_ponytail" && (
        <path d="M84 32 C106 34, 108 72, 94 90 C88 78, 86 58, 82 44 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_braids" && (
        <>
          <rect x="28" y="54" width="10" height="44" rx="5" fill={hairCol} stroke={stroke} strokeWidth="2.3" />
          <rect x="90" y="54" width="10" height="44" rx="5" fill={hairCol} stroke={stroke} strokeWidth="2.3" />
        </>
      )}
      {c.hairstyle === "hair_curly" && (
        <>
          <circle cx="38" cy="40" r="14" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
          <circle cx="90" cy="40" r="14" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
          <circle cx="64" cy="26" r="16" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
        </>
      )}
      {c.hairstyle === "hair_afro" && (
        <circle cx="64" cy="42" r="36" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_locs" && (
        <>
          <rect x="29" y="38" width="9" height="52" rx="4" fill={hairCol} stroke={stroke} strokeWidth="2.2" />
          <rect x="90" y="38" width="9" height="52" rx="4" fill={hairCol} stroke={stroke} strokeWidth="2.2" />
        </>
      )}

      {/* Layer 2 & 3: Body & Neck */}
      {c.clothing === "cloth_cape" && (
        <path d="M26 94 L102 94 L108 128 L20 128 Z" fill="#B91C1C" stroke={stroke} strokeWidth="2.2" />
      )}
      <rect
        x={shoulderX}
        y="90"
        width={shoulderWidth}
        height="38"
        rx="18"
        fill={c.clothing === "cloth_labcoat" ? "#F8FAFC" : clothCol}
        stroke={stroke}
        strokeWidth="2.5"
      />
      <rect x="55" y="76" width="18" height="20" rx="6" fill={skin} stroke={stroke} strokeWidth="2.5" />

      {/* Layer 4: Clothing details */}
      {c.clothing === "cloth_hoodie" && (
        <path d="M46 92 Q64 106 82 92" fill="none" stroke="#FFFFFF" strokeWidth="3" strokeLinecap="round" />
      )}
      {(c.clothing === "cloth_jacket" || c.clothing === "cloth_bomber" || c.clothing === "cloth_denim" || c.clothing === "cloth_tracksuit") && (
        <path d="M64 94 L64 128" stroke="#FFFFFF" strokeWidth="3" />
      )}
      {(c.clothing === "cloth_blazer" || c.clothing === "cloth_cardigan" || c.clothing === "cloth_labcoat") && (
        <polygon points="52,92 64,114 76,92" fill="#FFFFFF" stroke={stroke} strokeWidth="2" />
      )}
      {(c.clothing === "cloth_jersey" || c.clothing === "cloth_windbreaker") && (
        <path d="M50 97 L78 97" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
      )}
      {c.clothing === "cloth_tunic" && (
        <rect x="58" y="92" width="12" height="36" fill="#FDE68A" opacity="0.85" />
      )}
      {(c.clothing === "cloth_turtleneck" || c.clothing === "cloth_sweater") && (
        <rect x="52" y="88" width="24" height="8" rx="3" fill={clothCol} stroke={stroke} strokeWidth="2" />
      )}
      {(c.clothing === "cloth_vest" || c.clothing === "cloth_overalls") && (
        <>
          <rect x="46" y="92" width="8" height="36" fill="#1E293B" />
          <rect x="74" y="92" width="8" height="36" fill="#1E293B" />
        </>
      )}
      {(c.clothing === "cloth_pilot" || c.clothing === "cloth_cyber_vest") && (
        <polygon points="48,96 80,96 74,112 54,112" fill="#38BDF8" stroke={stroke} strokeWidth="2" />
      )}
      {c.clothing === "cloth_polo" && (
        <path d="M56 91 L64 99 L72 91" fill="#FFFFFF" stroke={stroke} strokeWidth="2" />
      )}

      {/* Layer 6: Ears */}
      <circle cx="35" cy="58" r="7" fill={skin} stroke={stroke} strokeWidth="2.5" />
      <circle cx="93" cy="58" r="7" fill={skin} stroke={stroke} strokeWidth="2.5" />

      {/* Layer 5: Face Shape (12 variations) */}
      {c.face_shape === "face_round" ? (
        <circle cx="64" cy="56" r="28" fill={skin} stroke={stroke} strokeWidth="2.5" />
      ) : c.face_shape === "face_square" || c.face_shape === "face_chiseled" ? (
        <rect x="37" y="28" width="54" height="56" rx="12" fill={skin} stroke={stroke} strokeWidth="2.5" />
      ) : c.face_shape === "face_heart" || c.face_shape === "face_diamond" ? (
        <path d="M36 50 C36 30, 92 30, 92 50 C92 70, 72 84, 64 85 C56 84, 36 70, 36 50 Z" fill={skin} stroke={stroke} strokeWidth="2.5" />
      ) : c.face_shape === "face_tall" ? (
        <rect x="39" y="24" width="50" height="63" rx="24" fill={skin} stroke={stroke} strokeWidth="2.5" />
      ) : c.face_shape === "face_wide" || c.face_shape === "face_shield" ? (
        <rect x="34" y="29" width="60" height="54" rx="22" fill={skin} stroke={stroke} strokeWidth="2.5" />
      ) : c.face_shape === "face_hex" ? (
        <polygon points="44,28 84,28 93,52 82,80 64,86 46,80 35,52" fill={skin} stroke={stroke} strokeWidth="2.5" strokeLinejoin="round" />
      ) : (
        <rect x="37" y="27" width="54" height="58" rx="26" fill={skin} stroke={stroke} strokeWidth="2.5" />
      )}

      {/* Layer 7: Eyes (10 styles) */}
      {c.eyes === "eyes_cyber" || c.eyes === "eyes_scanner" ? (
        <rect x="44" y="49" width="40" height="10" rx="5" fill="#0F172A" stroke={c.eyes === "eyes_scanner" ? "#10B981" : "#38BDF8"} strokeWidth="2" />
      ) : c.eyes === "eyes_relaxed" || c.eyes === "eyes_cheerful" ? (
        <>
          <path d={c.eyes === "eyes_cheerful" ? "M46 56 Q51 50 56 56" : "M46 54 Q51 58 56 54"} fill="none" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
          <path d={c.eyes === "eyes_cheerful" ? "M72 56 Q77 50 82 56" : "M72 54 Q77 58 82 54"} fill="none" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
        </>
      ) : c.eyes === "eyes_cool" ? (
        <>
          <line x1="45" y1="53" x2="57" y2="53" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
          <circle cx="51" cy="56" r="3" fill={stroke} />
          <line x1="71" y1="53" x2="83" y2="53" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
          <circle cx="77" cy="56" r="3" fill={stroke} />
        </>
      ) : (
        <>
          <circle cx="51" cy="54" r={c.eyes === "eyes_wide" || c.expression === "expr_surprised" ? 5.5 : 4.5} fill={stroke} />
          <circle cx="77" cy="54" r={c.eyes === "eyes_wide" || c.expression === "expr_surprised" ? 5.5 : 4.5} fill={stroke} />
          <circle cx="52.5" cy="52.5" r={c.eyes === "eyes_spark" ? 2.1 : 1.5} fill="#FFFFFF" />
          <circle cx="78.5" cy="52.5" r={c.eyes === "eyes_spark" ? 2.1 : 1.5} fill="#FFFFFF" />
        </>
      )}

      {/* Layer 8: Eyebrows (8 styles) */}
      {c.eyebrows === "brows_focused" ? (
        <>
          <path d="M45 45 L57 48" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
          <path d="M83 45 L71 48" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
        </>
      ) : c.eyebrows === "brows_arched" || c.eyebrows === "brows_raised" ? (
        <>
          <path d="M45 46 Q51 40 57 46" fill="none" stroke={stroke} strokeWidth="2.5" strokeLinecap="round" />
          <path d="M71 46 Q77 40 83 46" fill="none" stroke={stroke} strokeWidth="2.5" strokeLinecap="round" />
        </>
      ) : c.eyebrows === "brows_notch" ? (
        <>
          <path d="M45 45 L51 45 M54 45 L57 45" stroke={stroke} strokeWidth="3" strokeLinecap="round" />
          <path d="M71 45 L83 45" stroke={stroke} strokeWidth="3" strokeLinecap="round" />
        </>
      ) : (
        <>
          <path d="M45 46 Q51 44 57 46" fill="none" stroke={stroke} strokeWidth={c.eyebrows === "brows_bold" ? 3.8 : c.eyebrows === "brows_thin" ? 1.8 : 2.5} strokeLinecap="round" />
          <path d="M71 46 Q77 44 83 46" fill="none" stroke={stroke} strokeWidth={c.eyebrows === "brows_bold" ? 3.8 : c.eyebrows === "brows_thin" ? 1.8 : 2.5} strokeLinecap="round" />
        </>
      )}

      {/* Layer 9: Mouth & Expression (8 styles) */}
      {c.expression === "expr_sad" ? (
        <path d="M56 72 Q64 66 72 72" fill="none" stroke={stroke} strokeWidth="2.6" strokeLinecap="round" />
      ) : c.expression === "expr_surprised" || c.mouth === "mouth_whistle" ? (
        <circle cx="64" cy="70" r={c.mouth === "mouth_whistle" ? 3.2 : 4.5} fill={stroke} />
      ) : c.mouth === "mouth_open" || c.mouth === "mouth_laugh" || c.expression === "expr_excited" || c.expression === "expr_victory" ? (
        <path d="M53 66 Q64 78 75 66 Z" fill="#FFFFFF" stroke={stroke} strokeWidth="2.3" />
      ) : c.mouth === "mouth_grin" ? (
        <path d="M53 67 Q64 76 75 67" fill="none" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
      ) : c.mouth === "mouth_smirk" ? (
        <path d="M56 69 Q66 72 74 66" fill="none" stroke={stroke} strokeWidth="2.6" strokeLinecap="round" />
      ) : c.mouth === "mouth_calm" || c.mouth === "mouth_determined" || c.expression === "expr_neutral" ? (
        <line x1="56" y1="69" x2="72" y2="69" stroke={stroke} strokeWidth="2.6" strokeLinecap="round" />
      ) : (
        <path d="M55 67 Q64 74 73 67" fill="none" stroke={stroke} strokeWidth="2.6" strokeLinecap="round" />
      )}

      {/* Layer 11: Front Hairstyles */}
      {(c.hairstyle === "hair_short" || c.hairstyle === "hair_fade" || c.hairstyle === "hair_buzz") && (
        <path
          d={c.hairstyle === "hair_buzz" ? "M38 44 C38 25, 90 25, 90 44 Z" : "M36 47 C36 22, 92 22, 92 47 C84 36, 44 36, 36 47 Z"}
          fill={hairCol}
          stroke={stroke}
          strokeWidth="2.5"
        />
      )}
      {(c.hairstyle === "hair_wave" || c.hairstyle === "hair_side_part" || c.hairstyle === "hair_fringe") && (
        <path
          d="M35 48 C34 20, 94 20, 92 46 C76 32, 52 44, 35 48 Z"
          fill={hairCol}
          stroke={stroke}
          strokeWidth="2.5"
        />
      )}
      {c.hairstyle === "hair_pompadour" && (
        <path d="M36 46 C32 14, 96 14, 92 46 C78 30, 50 32, 36 46 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}
      {c.hairstyle === "hair_mohawk" && (
        <path d="M54 40 L58 10 L70 10 L74 40 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" strokeLinejoin="round" />
      )}
      {c.hairstyle === "hair_spiky" && (
        <path d="M36 46 L44 22 L56 32 L64 16 L74 32 L86 22 L92 46 C78 38, 50 38, 36 46 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" strokeLinejoin="round" />
      )}
      {(c.hairstyle === "hair_bun" || c.hairstyle === "hair_twin_buns" || c.hairstyle === "hair_ponytail" || c.hairstyle === "hair_braids") && (
        <path d="M37 46 C38 25, 90 25, 91 46 C78 36, 50 36, 37 46 Z" fill={hairCol} stroke={stroke} strokeWidth="2.5" />
      )}

      {/* Layer 12: Headwear */}
      {c.headwear === "head_cap" && (
        <>
          <path d="M36 40 C38 20, 90 20, 92 40 Z" fill={clothCol} stroke={stroke} strokeWidth="2.5" />
          <path d="M35 40 L102 42 L94 46 L35 43 Z" fill={clothCol} stroke={stroke} strokeWidth="2.2" />
        </>
      )}
      {c.headwear === "head_beanie" && (
        <>
          <path d="M36 42 C36 18, 92 18, 92 42 Z" fill={clothCol} stroke={stroke} strokeWidth="2.5" />
          <rect x="34" y="36" width="60" height="9" rx="4" fill="#FFFFFF" stroke={stroke} strokeWidth="2.2" />
        </>
      )}
      {c.headwear === "head_visor" && (
        <rect x="35" y="34" width="58" height="10" rx="5" fill="#38BDF8" stroke={stroke} strokeWidth="2.2" />
      )}
      {c.headwear === "head_crown" && (
        <polygon points="42,33 46,16 56,26 64,13 72,26 82,16 86,33" fill="#FBBF24" stroke={stroke} strokeWidth="2.4" strokeLinejoin="round" />
      )}

      {/* Layer 13: Accessories */}
      {c.accessories === "acc_glasses" && (
        <g stroke={stroke} strokeWidth="2.3" fill="rgba(255,255,255,0.25)">
          <rect x="42" y="48" width="18" height="12" rx="4" />
          <rect x="68" y="48" width="18" height="12" rx="4" />
          <line x1="60" y1="53" x2="68" y2="53" />
        </g>
      )}
      {c.accessories === "acc_shades" && (
        <g stroke={stroke} strokeWidth="2.3" fill="#0F172A">
          <rect x="41" y="48" width="19" height="12" rx="3" />
          <rect x="68" y="48" width="19" height="12" rx="3" />
          <line x1="60" y1="52" x2="68" y2="52" />
        </g>
      )}
      {c.accessories === "acc_headphones" && (
        <g stroke={stroke} strokeWidth="2.4">
          <path d="M33 56 C30 22, 98 22, 95 56" fill="none" strokeWidth="4" />
          <rect x="27" y="48" width="10" height="18" rx="4" fill={clothCol} />
          <rect x="91" y="48" width="10" height="18" rx="4" fill={clothCol} />
        </g>
      )}
      {c.accessories === "acc_earpiece" && (
        <circle cx="95" cy="60" r="4" fill="#38BDF8" stroke={stroke} strokeWidth="2" />
      )}
    </svg>
  );
});
