import { useState, type FormEvent } from "react";
import { Building2, Check, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { apiFetch, ApiError, type FarmDto } from "../api/client";
import { AppShell } from "../components/AppShell";
import { EmptyState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

export function ProfileScreen() {
  const { t } = useTranslation();
  const {
    user,
    farms,
    activeFarmId,
    accessToken,
    isAuthenticated,
    switchFarm,
    refreshFarms,
    logout,
  } = useAuth();

  const [newFarmName, setNewFarmName] = useState("");
  const [villageCity, setVillageCity] = useState("");
  const [district, setDistrict] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleCreateFarm(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !newFarmName.trim()) return;
    setError(null);
    setSaving(true);
    try {
      await apiFetch<FarmDto>("/farms", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          name: newFarmName.trim(),
          village_city: villageCity.trim() || null,
          district: district.trim() || null,
        }),
      });
      setNewFarmName("");
      setVillageCity("");
      setDistrict("");
      await refreshFarms();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.profile")}</h1>

        {!isAuthenticated || !user ? (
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
            <section className="rounded-3xl border border-green-100 bg-white p-6 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">{user.full_name}</h2>
                  <p className="text-sm text-slate-600">
                    {user.mobile_number || user.email}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => void logout()}
                  className="min-h-11 rounded-xl border border-red-200 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50"
                >
                  {t("common.signOut")}
                </button>
              </div>
            </section>

            <section className="space-y-4 rounded-3xl border border-green-100 bg-white p-6 shadow-xs">
              <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                <Building2 className="h-5 w-5 text-green-700" aria-hidden="true" />
                <span>{t("auth.myFarms")}</span>
              </h2>

              <div className="grid gap-3 sm:grid-cols-2">
                {farms.map((farm) => {
                  const isSelected = farm.id === activeFarmId;
                  return (
                    <div
                      key={farm.id}
                      className={`flex items-center justify-between rounded-2xl border p-4 ${
                        isSelected
                          ? "border-green-600 bg-green-50/70"
                          : "border-slate-200 bg-white"
                      }`}
                    >
                      <div>
                        <div className="font-bold text-slate-900">{farm.name}</div>
                        {(farm.village_city || farm.district) && (
                          <div className="text-xs text-slate-500">
                            {[farm.village_city, farm.district].filter(Boolean).join(", ")}
                          </div>
                        )}
                      </div>
                      {isSelected ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-green-700 px-3 py-1 text-xs font-bold text-white">
                          <Check className="h-3.5 w-3.5" aria-hidden="true" />
                          {t("auth.activeBadge")}
                        </span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => switchFarm(farm.id)}
                          className="min-h-10 rounded-xl border border-green-600 px-3 py-1.5 text-xs font-bold text-green-800 hover:bg-green-50"
                        >
                          {t("auth.switchToFarm")}
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>

              <form onSubmit={handleCreateFarm} className="mt-4 space-y-3 border-t border-green-100 pt-4">
                <h3 className="text-sm font-bold text-slate-800">{t("auth.addFarm")}</h3>
                {error && (
                  <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs font-medium text-red-700">
                    {error}
                  </div>
                )}
                <div className="grid gap-3 sm:grid-cols-3">
                  <input
                    type="text"
                    required
                    value={newFarmName}
                    onChange={(e) => setNewFarmName(e.target.value)}
                    placeholder={t("auth.farmName")}
                    className="min-h-11 rounded-xl border border-slate-200 px-3.5 text-sm focus:border-green-600 focus:outline-none"
                  />
                  <input
                    type="text"
                    value={villageCity}
                    onChange={(e) => setVillageCity(e.target.value)}
                    placeholder={t("auth.villageCity")}
                    className="min-h-11 rounded-xl border border-slate-200 px-3.5 text-sm focus:border-green-600 focus:outline-none"
                  />
                  <input
                    type="text"
                    value={district}
                    onChange={(e) => setDistrict(e.target.value)}
                    placeholder={t("auth.district")}
                    className="min-h-11 rounded-xl border border-slate-200 px-3.5 text-sm focus:border-green-600 focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-green-800"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  <span>{t("auth.addFarm")}</span>
                </button>
              </form>
            </section>
          </>
        )}
      </div>
    </AppShell>
  );
}
