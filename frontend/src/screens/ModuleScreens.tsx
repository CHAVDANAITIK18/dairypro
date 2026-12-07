import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { AppShell } from "../components/AppShell";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { EmptyState } from "../components/StatusStates";

export function SettingsScreen() {
  const { t } = useTranslation();

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.settings")}</h1>
        <div className="rounded-2xl border border-green-100 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">{t("common.language")}</h2>
              <p className="text-sm text-slate-500">{t("brand.tagline")}</p>
            </div>
            <LanguageSwitcher />
          </div>
        </div>
      </div>
    </AppShell>
  );
}

export function ModuleScaffoldScreen({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation();

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-slate-900">{t(titleKey)}</h1>
          <Link
            to="/"
            className="inline-flex min-h-11 items-center rounded-xl border border-green-200 bg-white px-4 py-2 text-sm font-semibold text-green-800 hover:bg-green-50"
          >
            {t("common.backToDashboard")}
          </Link>
        </div>
        <EmptyState
          title={t(titleKey)}
          subtitle={t("common.comingInPhase")}
        />
      </div>
    </AppShell>
  );
}
