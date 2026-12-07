import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Pencil, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type AnimalDto,
  type MilkProductionDto,
  type MilkReportsDto,
  type PaginatedAnimalsDto,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

export function MilkProductionScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [records, setRecords] = useState<MilkProductionDto[]>([]);
  const [reports, setReports] = useState<MilkReportsDto | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [animalId, setAnimalId] = useState("");
  const [recordedDate, setRecordedDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [session, setSession] = useState<"morning" | "evening">("morning");
  const [quantityLitres, setQuantityLitres] = useState("");
  const [fat, setFat] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editQty, setEditQty] = useState("");
  const [editReason, setEditReason] = useState("");

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [animalsResp, recResp, repResp] = await Promise.all([
        apiFetch<PaginatedAnimalsDto>("/animals?limit=100", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<MilkProductionDto[]>("/milk-production", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<MilkReportsDto>("/milk-production/reports", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setAnimals(animalsResp.items);
      setRecords(recResp);
      setReports(repResp);
      if (!animalId && animalsResp.items.length > 0) {
        setAnimalId(animalsResp.items[0].id);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, animalId, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId || !animalId) return;
    setError(null);
    try {
      await apiFetch<MilkProductionDto>("/milk-production", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          animal_id: animalId,
          recorded_date: recordedDate,
          session,
          quantity_litres: Number(quantityLitres),
          fat_percentage: fat ? Number(fat) : null,
        }),
      });
      setQuantityLitres("");
      setFat("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  async function handleSaveEdit(recordId: string) {
    if (!accessToken || !activeFarmId) return;
    try {
      await apiFetch<MilkProductionDto>(`/milk-production/${recordId}`, {
        method: "PATCH",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          quantity_litres: Number(editQty),
          edited_reason: editReason.trim() || null,
        }),
      });
      setEditingId(null);
      setEditQty("");
      setEditReason("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.milkProduction")}</h1>

        {!isAuthenticated ? (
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
        ) : (
          <>
            {reports && (
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs font-semibold text-slate-500">{t("milk.totalLitres")}</div>
                  <div className="mt-1 text-2xl font-extrabold text-green-800">
                    {reports.total_litres} L
                  </div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs font-semibold text-slate-500">{t("milk.thisMonth")}</div>
                  <div className="mt-1 text-2xl font-extrabold text-slate-900">
                    {reports.month_comparison.current_period_litres} L
                  </div>
                </div>
              </div>
            )}

            <form
              onSubmit={handleSubmit}
              className="space-y-4 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              <h2 className="text-base font-bold text-slate-900">{t("milk.recordMilk")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-5">
                <select
                  aria-label={t("milk.selectAnimal")}
                  required
                  value={animalId}
                  onChange={(e) => setAnimalId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm sm:col-span-2"
                >
                  <option value="">{t("milk.selectAnimal")}</option>
                  {animals.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.animal_code} · {a.name}
                    </option>
                  ))}
                </select>
                <input
                  type="date"
                  required
                  value={recordedDate}
                  onChange={(e) => setRecordedDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <select
                  aria-label={t("milk.session")}
                  value={session}
                  onChange={(e) => setSession(e.target.value as "morning" | "evening")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="morning">{t("milk.morning")}</option>
                  <option value="evening">{t("milk.evening")}</option>
                </select>
                <input
                  type="number"
                  required
                  min="0"
                  step="0.1"
                  value={quantityLitres}
                  onChange={(e) => setQuantityLitres(e.target.value)}
                  placeholder={t("milk.quantity")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <input
                  type="number"
                  min="0"
                  max="20"
                  step="0.1"
                  value={fat}
                  onChange={(e) => setFat(e.target.value)}
                  placeholder={t("milk.fat")}
                  className="min-h-11 w-36 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <button
                  type="submit"
                  className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-green-800"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  <span>{t("common.save")}</span>
                </button>
              </div>
            </form>

            {reports && reports.daily.length > 0 && (
              <section className="rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
                <h2 className="mb-3 text-base font-bold text-slate-900">{t("milk.dailyTrend")}</h2>
                <div className="space-y-2">
                  {reports.daily.slice(-7).map((d) => {
                    const max = Math.max(...reports.daily.map((x) => Number(x.total_litres)), 1);
                    const pct = Math.min(100, Math.round((Number(d.total_litres) / max) * 100));
                    return (
                      <div key={d.date} className="flex items-center gap-3 text-xs">
                        <span className="w-24 font-semibold text-slate-600">{d.date}</span>
                        <div className="h-5 flex-1 overflow-hidden rounded-full bg-green-50">
                          <div className="h-full rounded-full bg-green-600" style={{ width: `${pct}%` }} />
                        </div>
                        <span className="w-16 text-right font-bold text-slate-800">
                          {d.total_litres} L
                        </span>
                      </div>
                    );
                  })}
                </div>
              </section>
            )}

            {loading ? (
              <LoadingState />
            ) : records.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {records.map((rec) => (
                  <div
                    key={rec.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-green-100 bg-white p-4"
                  >
                    <div>
                      <div className="text-sm font-bold text-slate-900">
                        {rec.animal_code} · {rec.animal_name} — {rec.quantity_litres} L
                      </div>
                      <div className="text-xs text-slate-500">
                        {rec.recorded_date} · {t(`milk.${rec.session}`)}
                        {rec.edited_reason ? ` · ${rec.edited_reason}` : ""}
                      </div>
                    </div>

                    {editingId === rec.id ? (
                      <div className="flex flex-wrap gap-2">
                        <input
                          type="number"
                          step="0.1"
                          value={editQty}
                          onChange={(e) => setEditQty(e.target.value)}
                          className="min-h-9 w-24 rounded-lg border border-slate-200 px-2 text-xs"
                        />
                        <input
                          type="text"
                          value={editReason}
                          onChange={(e) => setEditReason(e.target.value)}
                          placeholder={t("milk.editReason")}
                          className="min-h-9 rounded-lg border border-slate-200 px-2 text-xs"
                        />
                        <button
                          type="button"
                          onClick={() => void handleSaveEdit(rec.id)}
                          className="rounded-lg bg-green-700 px-3 py-1.5 text-xs font-bold text-white"
                        >
                          {t("common.save")}
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => {
                          setEditingId(rec.id);
                          setEditQty(rec.quantity_litres);
                          setEditReason(rec.edited_reason ?? "");
                        }}
                        className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-green-200 px-3 py-1.5 text-xs font-semibold text-green-800"
                      >
                        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{t("common.edit")}</span>
                      </button>
                    )}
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
