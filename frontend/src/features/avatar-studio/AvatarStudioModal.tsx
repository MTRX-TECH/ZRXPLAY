import { useEffect, useState } from "react";
import { Shuffle, RotateCcw, Check, Lock, X } from "lucide-react";
import { AvatarAssetItem, AvatarConfig, AvatarPresetItem } from "../../types";
import { AvatarRenderer, DEFAULT_AVATAR_CONFIG } from "../../components/avatar/AvatarRenderer";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";
import { api } from "../../services/api";

const CATEGORIES: { id: string; label: string }[] = [
  { id: "base_character", label: "Body" },
  { id: "skin_tone", label: "Skin" },
  { id: "face_shape", label: "Face" },
  { id: "eyes", label: "Eyes" },
  { id: "eyebrows", label: "Brows" },
  { id: "mouth", label: "Mouth" },
  { id: "hairstyle", label: "Hair" },
  { id: "hair_color", label: "Hair Color" },
  { id: "clothing", label: "Outfit" },
  { id: "clothing_color", label: "Outfit Color" },
  { id: "headwear", label: "Headwear" },
  { id: "accessories", label: "Gear" },
  { id: "background", label: "Backdrop" },
  { id: "expression", label: "Expression" },
];

interface Props {
  initialConfig?: AvatarConfig | null;
  onSave: (config: AvatarConfig) => Promise<void> | void;
  onClose: () => void;
  unlockedIds?: string[];
}

export function AvatarStudioModal({
  initialConfig,
  onSave,
  onClose,
  unlockedIds = [],
}: Props) {
  const [assets, setAssets] = useState<AvatarAssetItem[]>([]);
  const [presets, setPresets] = useState<AvatarPresetItem[]>([]);
  const [activeCategory, setActiveCategory] = useState("hairstyle");
  const [draft, setDraft] = useState<AvatarConfig>(initialConfig || DEFAULT_AVATAR_CONFIG);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get<AvatarAssetItem[]>("/avatars/assets"),
      api.get<AvatarPresetItem[]>("/avatars/presets"),
    ]).then(([a, p]) => {
      setAssets(a);
      setPresets(p);
    });
  }, []);

  const isLocked = (item: AvatarAssetItem) =>
    (item.rarity === "rare" || item.rarity === "legendary") &&
    !unlockedIds.includes(item.asset_id);

  const handleRandomize = () => {
    const next = { ...draft };
    for (const cat of CATEGORIES) {
      const choices = assets.filter((a) => a.category === cat.id && !isLocked(a));
      if (choices.length > 0) {
        next[cat.id] = choices[Math.floor(Math.random() * choices.length)].asset_id;
      }
    }
    setDraft(next);
  };

  const handleReset = () => {
    setDraft(initialConfig || DEFAULT_AVATAR_CONFIG);
  };

  const handleConfirm = async () => {
    setSaving(true);
    try {
      await onSave(draft);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const categoryAssets = assets.filter((a) => a.category === activeCategory);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/70 p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label="ZRXPLAY Avatar Studio"
    >
      <div className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
          <div>
            <h2 className="text-lg font-extrabold text-slate-900">ZRXPLAY Avatar Studio</h2>
            <p className="text-xs text-slate-500">Original 2D Vector Identity • MTRX TECH</p>
          </div>
          <button
            onClick={onClose}
            aria-label="Close Avatar Studio"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="grid flex-1 overflow-y-auto md:grid-cols-5">
          {/* Left: Live Preview & Actions */}
          <div className="flex flex-col items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 p-4 sm:p-5 md:col-span-2 md:border-b-0 md:border-r">
            <div className="flex flex-col items-center gap-2.5">
              <div className="rounded-2xl border border-slate-200 bg-white p-2 sm:p-3 shadow-sm">
                <div className="sm:hidden">
                  <AvatarRenderer config={draft} size={136} alt="Avatar Preview" />
                </div>
                <div className="hidden sm:block">
                  <AvatarRenderer config={draft} size={200} alt="Avatar Preview" />
                </div>
              </div>
              <div className="flex flex-wrap justify-center gap-2">
                <Button size="sm" variant="secondary" onClick={handleRandomize}>
                  <Shuffle className="h-3.5 w-3.5" />
                  Randomize
                </Button>
                <Button size="sm" variant="ghost" onClick={handleReset}>
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reset
                </Button>
              </div>
            </div>

            {/* Starter Presets */}
            <div className="w-full space-y-2">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Starter Presets
              </p>
              <div className="grid grid-cols-3 gap-2">
                {presets.map((p) => (
                  <button
                    key={p.preset_id}
                    type="button"
                    onClick={() => setDraft(p.configuration)}
                    className="flex flex-col items-center gap-1 rounded-lg border border-slate-200 bg-white p-1.5 text-[11px] font-semibold hover:border-indigo-500"
                  >
                    <AvatarRenderer config={p.configuration} size={40} />
                    <span className="w-full truncate text-center">{p.display_name}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Right: Category Tabs & Asset Grid */}
          <div className="flex flex-col p-4 sm:p-5 md:col-span-3 space-y-4">
            <div className="flex gap-1.5 overflow-x-auto pb-1 sm:flex-wrap sm:overflow-visible">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setActiveCategory(cat.id)}
                  className={`shrink-0 rounded-lg px-3 py-2 text-xs font-semibold transition-colors ${
                    activeCategory === cat.id
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 overflow-y-auto pr-1">
              {categoryAssets.map((item) => {
                const selected = draft[activeCategory] === item.asset_id;
                const locked = isLocked(item);
                return (
                  <button
                    key={item.asset_id}
                    type="button"
                    disabled={locked}
                    onClick={() => setDraft((prev) => ({ ...prev, [activeCategory]: item.asset_id }))}
                    className={`flex flex-col items-start justify-between gap-2 rounded-xl border p-3 text-left transition-all ${
                      selected
                        ? "border-indigo-600 bg-indigo-50 ring-2 ring-indigo-600/20"
                        : locked
                        ? "border-slate-200 bg-slate-100 opacity-60 cursor-not-allowed"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex w-full items-center justify-between">
                      <span className="text-xs font-bold text-slate-900">{item.display_name}</span>
                      {locked && <Lock className="h-3.5 w-3.5 text-slate-500" />}
                    </div>
                    <Badge
                      tone={
                        item.rarity === "legendary"
                          ? "amber"
                          : item.rarity === "rare"
                          ? "indigo"
                          : item.rarity === "uncommon"
                          ? "emerald"
                          : "slate"
                      }
                    >
                      {item.rarity}
                    </Badge>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 border-t border-slate-200 bg-slate-50 px-5 py-3">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={handleConfirm} disabled={saving}>
            <Check className="h-4 w-4" />
            {saving ? "Saving..." : "Save & Confirm Avatar"}
          </Button>
        </div>
      </div>
    </div>
  );
}
