import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Plus, Trash2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type AnimalDto,
  type AnimalPerformanceDto,
  type DashboardKpiDto,
  type FeedExpenseDto,
  type MonthlyProfitLossDto,
  type OtherExpenseDto,
  type PaginatedAnimalsDto,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

function LoginGate() {
  const { t } = useTranslation();
  return (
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
  );
}

const FEED_CATS: FeedExpenseDto["feed_category"][] = [
  "cattle_feed",
  "green_fodder",
  "dry_fodder",
  "mineral_mix",
  "other_feed",
];

const OTHER_CATS: OtherExpenseDto["category"][] = [
  "medicines",
  "veterinary_fees",
  "labour",
  "electricity",
  "equipment",
  "transportation",
  "other",
];

export function FeedExpensesScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [items, setItems] = useState<FeedExpenseDto[]>([]);
  const [animalId, setAnimalId] = useState("");
  const [expenseDate, setExpenseDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [category, setCategory] = useState<FeedExpenseDto["feed_category"]>("cattle_feed");
  const [itemName, setItemName] = useState("");
  const [qtyKg, setQtyKg] = useState("");
  const [totalCost, setTotalCost] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [anResp, feedResp] = await Promise.all([
        apiFetch<PaginatedAnimalsDto>("/animals?limit=100", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<FeedExpenseDto[]>("/expenses/feed", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setAnimals(anResp.items);
      setItems(feedResp);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId) return;
    setError(null);
    try {
      await apiFetch<FeedExpenseDto>("/expenses/feed", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          animal_id: animalId || null,
          expense_date: expenseDate,
          feed_category: category,
          item_name: itemName,
          quantity_kg: qtyKg ? Number(qtyKg) : null,
          total_cost: Number(totalCost),
        }),
      });
      setItemName("");
      setQtyKg("");
      setTotalCost("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  async function handleDelete(id: string) {
    if (!accessToken || !activeFarmId) return;
    await apiFetch<void>(`/expenses/feed/${id}`, {
      method: "DELETE",
      token: accessToken,
      farmId: activeFarmId,
    });
    await loadData();
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-slate-900">{t("screens.feedExpenses")}</h1>
          <Link to="/expenses/other" className="rounded-xl border border-green-200 bg-white px-4 py-2 text-xs font-bold text-green-800">
            {t("screens.otherExpenses")}
          </Link>
        </div>

        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form onSubmit={handleSubmit} className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-slate-900">{t("finance.addFeedExpense")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value as FeedExpenseDto["feed_category"])}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  {FEED_CATS.map((c) => (
                    <option key={c} value={c}>
                      {t(`finance.feedCategories.${c}`)}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  required
                  value={itemName}
                  onChange={(e) => setItemName(e.target.value)}
                  placeholder={t("finance.itemName")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="date"
                  required
                  value={expenseDate}
                  onChange={(e) => setExpenseDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <select
                  value={animalId}
                  onChange={(e) => setAnimalId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="">{t("finance.wholeFarm")}</option>
                  {animals.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.animal_code} · {a.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="0"
                  step="0.1"
                  value={qtyKg}
                  onChange={(e) => setQtyKg(e.target.value)}
                  placeholder={t("finance.quantityKg")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  required
                  min="0"
                  step="0.01"
                  value={totalCost}
                  onChange={(e) => setTotalCost(e.target.value)}
                  placeholder={t("finance.totalCost")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <button
                type="submit"
                className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                <span>{t("common.save")}</span>
              </button>
            </form>

            {loading ? (
              <LoadingState />
            ) : items.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {items.map((f) => (
                  <div key={f.id} className="flex items-center justify-between rounded-2xl border border-green-100 bg-white p-4">
                    <div>
                      <div className="font-bold text-slate-900">
                        {f.item_name} — ₹{f.total_cost}
                      </div>
                      <div className="text-xs text-slate-500">
                        {f.expense_date} · {t(`finance.feedCategories.${f.feed_category}`)}
                        {f.animal_name ? ` · ${f.animal_name}` : ""}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => void handleDelete(f.id)}
                      aria-label="Delete"
                      className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}

export function OtherExpensesScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [items, setItems] = useState<OtherExpenseDto[]>([]);
  const [expenseDate, setExpenseDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [category, setCategory] = useState<OtherExpenseDto["category"]>("labour");
  const [title, setTitle] = useState("");
  const [amount, setAmount] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<OtherExpenseDto[]>("/expenses/other", {
        token: accessToken,
        farmId: activeFarmId,
      });
      setItems(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId) return;
    setError(null);
    try {
      await apiFetch<OtherExpenseDto>("/expenses/other", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          expense_date: expenseDate,
          category,
          title,
          amount: Number(amount),
        }),
      });
      setTitle("");
      setAmount("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.otherExpenses")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form onSubmit={handleSubmit} className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-slate-900">{t("finance.addOtherExpense")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-4">
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value as OtherExpenseDto["category"])}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  {OTHER_CATS.map((c) => (
                    <option key={c} value={c}>
                      {t(`finance.otherCategories.${c}`)}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder={t("finance.title")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="date"
                  required
                  value={expenseDate}
                  onChange={(e) => setExpenseDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  required
                  min="0"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder={t("finance.amount")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <button
                type="submit"
                className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                <span>{t("common.save")}</span>
              </button>
            </form>

            {loading ? (
              <LoadingState />
            ) : items.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {items.map((o) => (
                  <div key={o.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="font-bold text-slate-900">
                      {o.title} — ₹{o.amount}
                    </div>
                    <div className="text-xs text-slate-500">
                      {o.expense_date} · {t(`finance.otherCategories.${o.category}`)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}

export function IncomeProfitScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [kpi, setKpi] = useState<DashboardKpiDto | null>(null);
  const [pnl, setPnl] = useState<MonthlyProfitLossDto[]>([]);
  const [perf, setPerf] = useState<AnimalPerformanceDto[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [kData, pData, aData] = await Promise.all([
        apiFetch<DashboardKpiDto>("/analytics/dashboard", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<MonthlyProfitLossDto[]>("/analytics/profit-loss", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<AnimalPerformanceDto[]>("/analytics/animal-performance", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setKpi(kData);
      setPnl(pData);
      setPerf(aData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <AppShell>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.analytics")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadData()} />
        ) : (
          kpi && (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("finance.billedIncome")}</div>
                  <div className="mt-1 text-xl font-extrabold text-slate-900">₹{kpi.total_billed_income}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("finance.cashCollected")}</div>
                  <div className="mt-1 text-xl font-extrabold text-green-700">₹{kpi.total_cash_collected}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("finance.receivables")}</div>
                  <div className="mt-1 text-xl font-extrabold text-amber-700">₹{kpi.outstanding_receivables}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("finance.totalExpenses")}</div>
                  <div className="mt-1 text-xl font-extrabold text-red-700">₹{kpi.total_expenses}</div>
                </div>
                <div className="rounded-2xl border border-green-200 bg-green-50 p-4">
                  <div className="text-xs font-semibold text-green-800">{t("finance.netProfit")}</div>
                  <div className="mt-1 text-xl font-extrabold text-green-900">₹{kpi.net_profit}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("finance.netCashFlow")}</div>
                  <div className="mt-1 text-xl font-extrabold text-slate-900">₹{kpi.net_cash_flow}</div>
                </div>
              </div>

              {pnl.length > 0 && (
                <section className="rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
                  <h2 className="mb-3 text-base font-bold text-slate-900">{t("finance.monthlyChart")}</h2>
                  <div className="space-y-3">
                    {pnl.map((m) => (
                      <div key={m.month} className="space-y-1 rounded-xl bg-[#F9FCFA] p-3 text-xs">
                        <div className="flex justify-between font-bold text-slate-800">
                          <span>{m.month}</span>
                          <span>
                            {t("finance.netProfit")}: ₹{m.net_profit}
                          </span>
                        </div>
                        <div className="flex gap-4 text-slate-600">
                          <span>{t("finance.billedIncome")}: ₹{m.billed_income}</span>
                          <span>{t("finance.totalExpenses")}: ₹{m.total_expenses}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {perf.length > 0 && (
                <section className="rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
                  <h2 className="mb-3 text-base font-bold text-slate-900">{t("finance.animalPerformance")}</h2>
                  <div className="space-y-2">
                    {perf.map((a) => (
                      <div key={a.animal_id} className="flex items-center justify-between rounded-xl border border-green-50 p-3 text-sm">
                        <span className="font-bold text-slate-900">
                          {a.animal_code} · {a.animal_name}
                        </span>
                        <span className="text-xs text-slate-600">
                          {a.total_milk_litres} L · ₹{a.allocated_expenses}
                        </span>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )
        )}
      </div>
    </AppShell>
  );
}
