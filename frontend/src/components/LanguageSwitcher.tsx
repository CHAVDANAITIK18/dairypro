import { Globe } from "lucide-react";
import { useTranslation } from "react-i18next";

import { setAppLanguage, type SupportedLanguage } from "../i18n";

const LANGUAGES: { code: SupportedLanguage; label: string }[] = [
  { code: "gu", label: "ગુજરાતી" },
  { code: "hi", label: "हिन्दी" },
  { code: "en", label: "English" },
];

export function LanguageSwitcher({ compact = false }: { compact?: boolean }) {
  const { i18n, t } = useTranslation();
  const current = (i18n.language || "gu").split("-")[0] as SupportedLanguage;

  return (
    <div className="inline-flex items-center gap-1.5 rounded-xl border border-green-200 bg-white p-1 shadow-xs">
      {!compact && (
        <span className="flex items-center gap-1 px-2 text-xs font-medium text-green-800">
          <Globe className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="hidden sm:inline">{t("common.language")}</span>
        </span>
      )}
      {LANGUAGES.map((lang) => {
        const active = current === lang.code;
        return (
          <button
            key={lang.code}
            type="button"
            onClick={() => setAppLanguage(lang.code)}
            aria-pressed={active}
            className={`min-h-9 rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
              active
                ? "bg-green-700 text-white shadow-xs"
                : "text-slate-700 hover:bg-green-50 hover:text-green-800"
            }`}
          >
            {lang.label}
          </button>
        );
      })}
    </div>
  );
}
