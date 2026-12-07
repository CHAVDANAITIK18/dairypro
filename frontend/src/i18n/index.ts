import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "../locales/en.json";
import gu from "../locales/gu.json";
import hi from "../locales/hi.json";

export type SupportedLanguage = "gu" | "hi" | "en";

const STORAGE_KEY = "dairypro_language";

function safeGetStorageItem(key: string): string | null {
  try {
    if (typeof window !== "undefined" && typeof window.localStorage?.getItem === "function") {
      return window.localStorage.getItem(key);
    }
  } catch {
    return null;
  }
  return null;
}

function safeSetStorageItem(key: string, value: string): void {
  try {
    if (typeof window !== "undefined" && typeof window.localStorage?.setItem === "function") {
      window.localStorage.setItem(key, value);
    }
  } catch {
    // Ignore storage errors in restricted environments
  }
}

function getInitialLanguage(): SupportedLanguage {
  const saved = safeGetStorageItem(STORAGE_KEY);
  if (saved === "gu" || saved === "hi" || saved === "en") {
    return saved;
  }
  return "gu";
}

export function setAppLanguage(lang: SupportedLanguage): void {
  void i18n.changeLanguage(lang);
  safeSetStorageItem(STORAGE_KEY, lang);
  if (typeof document !== "undefined") {
    document.documentElement.lang = lang;
  }
}

void i18n.use(initReactI18next).init({
  resources: {
    gu: { translation: gu },
    hi: { translation: hi },
    en: { translation: en },
  },
  lng: getInitialLanguage(),
  fallbackLng: "gu",
  interpolation: {
    escapeValue: false,
  },
});

export default i18n;
