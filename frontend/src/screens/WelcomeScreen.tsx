import { ArrowRight, CheckCircle2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { BrandLogo } from "../components/BrandLogo";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

export function WelcomeScreen() {
  const { t } = useTranslation();

  const highlights = [
    t("screens.digitalIdCard"),
    t("screens.milkProduction"),
    t("screens.milkSales"),
    t("screens.vaccinations"),
    t("screens.analytics"),
  ];

  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-br from-white via-[#F4FAF6] to-green-50">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between p-4 sm:p-6">
        <BrandLogo />
        <LanguageSwitcher />
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center gap-8 px-4 py-8 sm:px-6 lg:flex-row lg:items-center">
        <div className="flex-1 space-y-5">
          <span className="inline-block rounded-full bg-green-100 px-3.5 py-1 text-xs font-bold text-green-800">
            {t("brand.name")} · {t("brand.tagline")}
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
            {t("welcome.headline")}
          </h1>
          <p className="text-base leading-relaxed text-slate-600">
            {t("welcome.description")}
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/login"
              className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-green-700 px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-green-800"
            >
              <span>{t("common.signIn")}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/register"
              className="inline-flex min-h-12 items-center rounded-xl border border-green-700 bg-white px-6 py-3 text-sm font-bold text-green-800 hover:bg-green-50"
            >
              {t("common.createAccount")}
            </Link>
            <Link
              to="/"
              className="inline-flex min-h-12 items-center rounded-xl px-4 py-3 text-sm font-semibold text-green-800 underline underline-offset-4 hover:text-green-950"
            >
              {t("screens.dashboard")}
            </Link>
          </div>
        </div>

        <div className="flex-1 rounded-3xl border border-green-100 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-base font-bold text-slate-900">
            {t("common.exploreFeatures")}
          </h2>
          <ul className="space-y-3">
            {highlights.map((label) => (
              <li
                key={label}
                className="flex items-center gap-3 rounded-xl bg-green-50/70 px-4 py-3 text-sm font-semibold text-green-950"
              >
                <CheckCircle2 className="h-5 w-5 shrink-0 text-green-700" aria-hidden="true" />
                <span>{label}</span>
              </li>
            ))}
          </ul>
        </div>
      </main>
    </div>
  );
}
