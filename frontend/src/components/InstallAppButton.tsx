import { useEffect, useState } from "react";
import { Download, X } from "lucide-react";
import { useTranslation } from "react-i18next";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
}

export function InstallAppButton() {
  const { t } = useTranslation();
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [isInstalled, setIsInstalled] = useState(false);
  const [showHelp, setShowHelp] = useState(false);

  useEffect(() => {
    const standalone =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(display-mode: standalone)").matches;
    if (standalone || (navigator as Navigator & { standalone?: boolean }).standalone === true) {
      setIsInstalled(true);
      return;
    }

    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
    };
    const onInstalled = () => {
      setIsInstalled(true);
      setDeferredPrompt(null);
      setShowHelp(false);
    };

    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (isInstalled) return null;

  async function handleInstallClick() {
    if (deferredPrompt) {
      await deferredPrompt.prompt();
      const choice = await deferredPrompt.userChoice;
      if (choice.outcome === "accepted") {
        setDeferredPrompt(null);
      }
      return;
    }
    setShowHelp((prev) => !prev);
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => void handleInstallClick()}
        className="inline-flex min-h-9 items-center gap-1.5 rounded-xl border border-green-200 bg-green-50 px-3 py-1.5 text-xs font-bold text-green-800 transition hover:bg-green-100"
      >
        <Download className="h-3.5 w-3.5" aria-hidden="true" />
        <span className="hidden sm:inline">{t("common.installApp")}</span>
        <span className="sm:hidden">{t("common.installShort")}</span>
      </button>

      {showHelp && (
        <div
          role="dialog"
          aria-label={t("common.installApp")}
          className="fixed inset-x-4 top-16 z-50 mx-auto max-w-sm rounded-2xl border border-green-200 bg-white p-4 text-xs text-slate-700 shadow-xl sm:absolute sm:inset-x-auto sm:top-11 sm:right-0 sm:w-80"
        >
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="text-sm font-bold text-green-900">{t("common.installApp")}</span>
            <button
              type="button"
              aria-label={t("common.cancel")}
              onClick={() => setShowHelp(false)}
              className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <p className="leading-relaxed">{t("common.installGuide")}</p>
        </div>
      )}
    </div>
  );
}
