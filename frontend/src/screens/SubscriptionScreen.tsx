import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Crown, Download, ExternalLink } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  API_BASE_URL,
  apiFetch,
  ApiError,
  type AdDto,
  type PlanDto,
  type SubscriptionMeDto,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

export function SubscriptionScreen() {
  const { t, i18n } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();
  const lang = (i18n.language || "gu").split("-")[0] as "gu" | "hi" | "en";

  const [plans, setPlans] = useState<PlanDto[]>([]);
  const [me, setMe] = useState<SubscriptionMeDto | null>(null);
  const [ads, setAds] = useState<AdDto[]>([]);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const planList = await apiFetch<PlanDto[]>("/subscriptions/plans");
      setPlans(planList);
      if (accessToken) {
        const [mySub, adList] = await Promise.all([
          apiFetch<SubscriptionMeDto>("/subscriptions/me", { token: accessToken }),
          apiFetch<AdDto[]>("/ads", { token: accessToken }),
        ]);
        setMe(mySub);
        setAds(adList);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleCheckout(planCode: string) {
    if (!accessToken) return;
    setStatusMessage(null);
    try {
      await apiFetch("/subscriptions/checkout", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ plan_code: planCode }),
      });
    } catch (err) {
      setStatusMessage(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  async function handleExportCsv() {
    if (!accessToken || !activeFarmId) return;
    setStatusMessage(null);
    const resp = await fetch(`${API_BASE_URL}/analytics/export`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "X-Farm-Id": activeFarmId,
        "Accept-Language": lang,
      },
    });
    if (!resp.ok) {
      const errData = await resp.json().catch(() => null);
      setStatusMessage(errData?.detail?.message || t("billing.premiumRequired"));
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "dairypro_report.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.subscription")}</h1>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadData()} />
        ) : (
          <>
            {!isAuthenticated && (
              <EmptyState
                title={t("common.loginRequired")}
                action={
                  <Link
                    to="/login"
                    className="inline-flex min-h-11 items-center rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
                  >
                    {t("common.signIn")}
                  </Link>
                }
              />
            )}

            {me && (
              <section className="rounded-3xl border border-green-200 bg-white p-5 shadow-xs">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-xs font-semibold text-green-700">
                      {t("billing.currentPlan")}
                    </div>
                    <div className="text-xl font-extrabold text-slate-900 uppercase">
                      {me.plan_code}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleExportCsv()}
                    className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-green-600 bg-green-50 px-4 py-2 text-xs font-bold text-green-800"
                  >
                    <Download className="h-4 w-4" aria-hidden="true" />
                    <span>{t("billing.exportCsv")}</span>
                  </button>
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl bg-[#F9FCFA] p-3">
                    <span className="text-slate-500">{t("billing.animalsQuota")}: </span>
                    <span className="font-bold text-slate-900">
                      {me.animals_used} / {me.max_animals}
                    </span>
                  </div>
                  <div className="rounded-xl bg-[#F9FCFA] p-3">
                    <span className="text-slate-500">{t("billing.farmsQuota")}: </span>
                    <span className="font-bold text-slate-900">
                      {me.farms_used} / {me.max_farms}
                    </span>
                  </div>
                </div>
              </section>
            )}

            {statusMessage && (
              <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm font-medium text-amber-900">
                {statusMessage}
              </div>
            )}

            <div className="grid gap-4 md:grid-cols-3">
              {plans.map((p) => {
                const localizedName =
                  lang === "gu" ? p.name_gu : lang === "hi" ? p.name_hi : p.name_en;
                return (
                  <div
                    key={p.plan_code}
                    className="flex flex-col justify-between rounded-3xl border border-green-100 bg-white p-6 shadow-xs"
                  >
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <h2 className="text-lg font-bold text-slate-900">{localizedName}</h2>
                        {p.data_export && <Crown className="h-5 w-5 text-amber-500" aria-hidden="true" />}
                      </div>
                      <div className="text-2xl font-extrabold text-green-800">
                        {Number(p.price_inr) === 0
                          ? t("billing.freeBadge")
                          : `₹${p.price_inr}`}
                      </div>
                      <ul className="space-y-2 text-xs text-slate-600">
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" aria-hidden="true" />
                          {t("billing.animalsQuota")}: {p.max_animals}
                        </li>
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" aria-hidden="true" />
                          {t("billing.farmsQuota")}: {p.max_farms}
                        </li>
                      </ul>
                    </div>

                    {p.plan_code !== "free" && isAuthenticated && (
                      <button
                        type="button"
                        onClick={() => void handleCheckout(p.plan_code)}
                        className="mt-5 min-h-11 w-full rounded-xl bg-green-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-green-800"
                      >
                        {t("billing.upgrade")}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>

            {ads.length > 0 && (
              <section className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
                <h2 className="text-base font-bold text-slate-900">{t("billing.sponsoredPartners")}</h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {ads.map((ad) => (
                    <div key={ad.id} className="rounded-2xl border border-green-100 bg-[#F9FCFA] p-4">
                      <div className="text-xs font-semibold text-green-700">{ad.advertiser_name}</div>
                      <div className="mt-1 font-bold text-slate-900">{ad.title}</div>
                      {ad.body && <p className="mt-1 text-xs text-slate-600">{ad.body}</p>}
                      {ad.target_url && (
                        <a
                          href={ad.target_url}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-2 inline-flex items-center gap-1 text-xs font-bold text-green-700"
                        >
                          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                          {ad.advertiser_name}
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
