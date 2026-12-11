import { useEffect, useState } from "react";

/**
 * Best-effort browser-level screen, clipboard, print, and shortcut guard
 * for active ZRXPLAY game rooms. Note: OS-level hardware screenshots or
 * system-level overlays cannot be blocked by web browsers.
 */
export function useScreenGuard(enabled = true) {
  const [obscured, setObscured] = useState(false);

  useEffect(() => {
    if (!enabled) return;

    document.body.classList.add("zrx-screen-protected");

    const preventDefault = (e: Event) => {
      e.preventDefault();
    };

    const onKeyDown = (e: KeyboardEvent) => {
      const key = e.key.toLowerCase();
      if (
        e.key === "PrintScreen" ||
        ((e.ctrlKey || e.metaKey) && key === "p") ||
        ((e.ctrlKey || e.metaKey) && e.shiftKey && (key === "s" || key === "i" || key === "c")) ||
        (e.metaKey && e.shiftKey && ["3", "4", "5"].includes(key)) ||
        e.key === "F12"
      ) {
        e.preventDefault();
        if (navigator.clipboard?.writeText) {
          navigator.clipboard.writeText("").catch(() => {});
        }
      }
    };

    const onVisibilityChange = () => {
      setObscured(document.hidden);
    };

    const onBlur = () => setObscured(true);
    const onFocus = () => setObscured(false);

    document.addEventListener("contextmenu", preventDefault);
    document.addEventListener("copy", preventDefault);
    document.addEventListener("cut", preventDefault);
    document.addEventListener("dragstart", preventDefault);
    window.addEventListener("keydown", onKeyDown, true);
    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("blur", onBlur);
    window.addEventListener("focus", onFocus);

    return () => {
      document.body.classList.remove("zrx-screen-protected");
      document.removeEventListener("contextmenu", preventDefault);
      document.removeEventListener("copy", preventDefault);
      document.removeEventListener("cut", preventDefault);
      document.removeEventListener("dragstart", preventDefault);
      window.removeEventListener("keydown", onKeyDown, true);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("blur", onBlur);
      window.removeEventListener("focus", onFocus);
    };
  }, [enabled]);

  return { obscured };
}
