import { useEffect, useState } from "react";
import { ArrowUpRight, IndianRupee, Milk, PawPrint, TrendingUp } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { apiFetch, type DashboardKpiDto } from "../api/client";
import { ALL_SCREENS } from "../app/routes";
import { AppShell } from "../components/AppShell";
import { useAuth } from "../context/AuthContext";

export function DashboardScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();
  const [kpi, setKpi] = useState<DashboardKpiDto | null>(null);

  useEffect(() => {
    if (!isAuthenticated || !accessToken || !activeFarmId) {
      setKpi(null);
      return;
    }
    void apiFetch<DashboardKpiDto>("/analytics/dashboard", {
      token: accessToken,
      farmId: activeFarmId,
    })
      .then(setKpi)
      .catch(() => setKpi(null));
  }, [isAuthenticated, accessToken, activeFarmId]);

  const kpis = [
    {
      label: t("dashboard.kpi.totalAnimals"),
      value: kpi ? String(kpi.total_animals) : "—",
      icon: PawPrint,
    },
    {
      label: t("dashboard.kpi.todayMilk"),
      value: kpi ? `${kpi.today_milk_litres} L` : "—",
      icon: Milk,
    },
    {
      label: t("dashboard.kpi.monthlyRevenue"),
      value: kpi ? `₹${kpi.total_billed_income}` : "—",
      icon: IndianRupee,
    },
    {
      label: t("dashboard.kpi.netProfit"),
      value: kpi ? `₹${kpi.net_profit}` : "—",
      icon: TrendingUp,
    },
  ];

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Welcome Hero Card */}
        <section className="rounded-3xl bg-gradient-to-r from-green-800 to-green-700 p-6 text-white shadow-sm">
          <h1 className="text-2xl font-bold">{t("dashboard.welcomeFarmer")}</h1>
          <p className="mt-1 text-sm text-green-100">{t("dashboard.subtitle")}</p>
          <p className="mt-4 inline-block rounded-xl bg-white/15 px-3.5 py-2 text-xs font-medium text-white">
            {t("dashboard.setupBanner")}
          </p>
          {!isAuthenticated && (
            <div className="mt-4 flex flex-wrap gap-3">
              <Link
                to="/login"
                className="inline-flex min-h-11 items-center rounded-xl bg-white px-5 py-2.5 text-sm font-bold text-green-800 shadow-xs hover:bg-green-50"
              >
                {t("common.signIn")}
              </Link>
              <Link
                to="/register"
                className="inline-flex min-h-11 items-center rounded-xl border border-white/60 px-5 py-2.5 text-sm font-bold text-white hover:bg-white/10"
              >
                {t("common.createAccount")}
              </Link>
            </div>
          )}
        </section>

        {/* KPI Cards */}
        <section className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          {kpis.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className="rounded-2xl border border-green-100 bg-white p-4 shadow-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-600">{item.label}</span>
                  <div className="rounded-xl bg-green-50 p-2 text-green-700">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                </div>
                <div className="mt-3 text-2xl font-extrabold text-slate-900">{item.value}</div>
              </div>
            );
          })}
        </section>

        {/* All 26 Screens Navigation Grid */}
        <section className="rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">{t("dashboard.allModules")}</h2>
            <Link
              to="/welcome"
              className="text-xs font-semibold text-green-700 hover:underline"
            >
              {t("screens.welcome")}
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {ALL_SCREENS.map((screen) => (
              <Link
                key={screen.key}
                to={screen.path}
                className="flex min-h-12 items-center justify-between rounded-xl border border-green-100 bg-[#F9FCFA] px-4 py-3 text-sm font-semibold text-slate-800 transition hover:border-green-300 hover:bg-green-50"
              >
                <span>
                  {screen.id}. {t(screen.titleKey)}
                </span>
                <ArrowUpRight className="h-4 w-4 shrink-0 text-green-700" aria-hidden="true" />
              </Link>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
