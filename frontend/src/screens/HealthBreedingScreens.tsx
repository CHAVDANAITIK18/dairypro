import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Plus, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type AnimalDto,
  type BreedingRecordDto,
  type HealthRecordDto,
  type PaginatedAnimalsDto,
  type PregnancyDto,
  type VaccinationDto,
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

export function BreedingScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [records, setRecords] = useState<BreedingRecordDto[]>([]);
  const [animalId, setAnimalId] = useState("");
  const [breedingDate, setBreedingDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [method, setMethod] = useState<"artificial_insemination" | "natural">("artificial_insemination");
  const [sire, setSire] = useState("");
  const [vet, setVet] = useState("");
  const [cost, setCost] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [animalsResp, brData] = await Promise.all([
        apiFetch<PaginatedAnimalsDto>("/animals?limit=100", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<BreedingRecordDto[]>("/breeding-records", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setAnimals(animalsResp.items);
      setRecords(brData);
      if (!animalId && animalsResp.items.length > 0) setAnimalId(animalsResp.items[0].id);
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
      await apiFetch<BreedingRecordDto>("/breeding-records", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          animal_id: animalId,
          breeding_date: breedingDate,
          method,
          sire_details: sire.trim() || null,
          technician_or_vet: vet.trim() || null,
          cost: cost ? Number(cost) : 0,
          create_suspected_pregnancy: true,
        }),
      });
      setSire("");
      setCost("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-slate-900">{t("screens.breeding")}</h1>
          <Link
            to="/pregnancies"
            className="rounded-xl bg-green-700 px-4 py-2 text-xs font-bold text-white"
          >
            {t("screens.pregnancies")}
          </Link>
        </div>

        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form
              onSubmit={handleSubmit}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              <h2 className="text-base font-bold text-slate-900">{t("healthBreeding.recordBreeding")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  required
                  value={animalId}
                  onChange={(e) => setAnimalId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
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
                  value={breedingDate}
                  onChange={(e) => setBreedingDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <select
                  value={method}
                  onChange={(e) => setMethod(e.target.value as "artificial_insemination" | "natural")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="artificial_insemination">{t("healthBreeding.ai")}</option>
                  <option value="natural">{t("healthBreeding.natural")}</option>
                </select>
                <input
                  type="text"
                  value={sire}
                  onChange={(e) => setSire(e.target.value)}
                  placeholder={t("healthBreeding.sireDetails")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="text"
                  value={vet}
                  onChange={(e) => setVet(e.target.value)}
                  placeholder={t("healthBreeding.vetOrTech")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={cost}
                  onChange={(e) => setCost(e.target.value)}
                  placeholder={t("healthBreeding.cost")}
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
            ) : records.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {records.map((r) => (
                  <div key={r.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="font-bold text-slate-900">
                      {r.animal_code} · {r.animal_name} — {r.breeding_date}
                    </div>
                    <div className="text-xs text-slate-600">
                      {r.method === "artificial_insemination"
                        ? t("healthBreeding.ai")
                        : t("healthBreeding.natural")}
                      {r.sire_details ? ` · ${r.sire_details}` : ""}
                      {Number(r.cost) > 0 ? ` · ₹${r.cost}` : ""}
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

export function PregnanciesScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [items, setItems] = useState<PregnancyDto[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [vetName, setVetName] = useState("");
  const [calvingCalfName, setCalvingCalfName] = useState("");

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<PregnancyDto[]>("/pregnancies", {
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

  async function handleConfirm(id: string) {
    if (!accessToken || !activeFarmId) return;
    try {
      await apiFetch<PregnancyDto>(`/pregnancies/${id}/confirm`, {
        method: "PATCH",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          confirmation_date: new Date().toISOString().slice(0, 10),
          confirmed_by_vet: vetName.trim() || "Veterinarian",
        }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  async function handleCalving(id: string) {
    if (!accessToken || !activeFarmId) return;
    try {
      await apiFetch<PregnancyDto>(`/pregnancies/${id}/calving`, {
        method: "PATCH",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          actual_calving_date: new Date().toISOString().slice(0, 10),
          calf_gender: "female",
          create_calf_profile: Boolean(calvingCalfName.trim()),
          calf_name: calvingCalfName.trim() || null,
        }),
      });
      setCalvingCalfName("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.pregnancies")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            {error && <ErrorState message={error} />}
            <div className="grid gap-3 rounded-2xl border border-green-100 bg-white p-4 sm:grid-cols-2">
              <input
                type="text"
                value={vetName}
                onChange={(e) => setVetName(e.target.value)}
                placeholder={t("healthBreeding.vetOrTech")}
                className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
              />
              <input
                type="text"
                value={calvingCalfName}
                onChange={(e) => setCalvingCalfName(e.target.value)}
                placeholder={t("healthBreeding.calfName")}
                className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
              />
            </div>
            {loading ? (
              <LoadingState />
            ) : items.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-3">
                {items.map((p) => (
                  <div key={p.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="font-bold text-slate-900">
                          {p.animal_code} · {p.animal_name}
                        </div>
                        <div className="mt-1 text-xs text-slate-600">
                          {p.date_source === "vet_confirmed"
                            ? `${t("healthBreeding.vetConfirmedDate")}: ${p.confirmed_calving_date}`
                            : `${t("healthBreeding.estimatedDate")}: ${p.estimated_calving_date ?? "—"}`}
                        </div>
                      </div>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold ${
                          p.is_vet_confirmed
                            ? "bg-green-100 text-green-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                        {p.date_source === "vet_confirmed"
                          ? t("healthBreeding.vetConfirmedDate")
                          : t("healthBreeding.estimatedDate")}
                      </span>
                    </div>
                    {p.status !== "calved" && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {!p.is_vet_confirmed && (
                          <button
                            type="button"
                            onClick={() => void handleConfirm(p.id)}
                            className="rounded-xl border border-green-600 px-3 py-1.5 text-xs font-bold text-green-800"
                          >
                            {t("healthBreeding.confirmByVet")}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => void handleCalving(p.id)}
                          className="rounded-xl bg-green-700 px-3 py-1.5 text-xs font-bold text-white"
                        >
                          {t("healthBreeding.recordCalving")}
                        </button>
                      </div>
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

export function VaccinationsScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [items, setItems] = useState<VaccinationDto[]>([]);
  const [animalId, setAnimalId] = useState("");
  const [vaccineName, setVaccineName] = useState("");
  const [vaxDate, setVaxDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [nextDue, setNextDue] = useState("");
  const [cost, setCost] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [animalsResp, vaxData] = await Promise.all([
        apiFetch<PaginatedAnimalsDto>("/animals?limit=100", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<VaccinationDto[]>("/vaccinations", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setAnimals(animalsResp.items);
      setItems(vaxData);
      if (!animalId && animalsResp.items.length > 0) setAnimalId(animalsResp.items[0].id);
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
      await apiFetch<VaccinationDto>("/vaccinations", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          animal_id: animalId,
          vaccine_name: vaccineName,
          vaccination_date: vaxDate,
          next_due_date: nextDue || null,
          cost: cost ? Number(cost) : 0,
        }),
      });
      setVaccineName("");
      setNextDue("");
      setCost("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.vaccinations")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form
              onSubmit={handleSubmit}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-5">
                <select
                  required
                  value={animalId}
                  onChange={(e) => setAnimalId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="">{t("milk.selectAnimal")}</option>
                  {animals.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.animal_code} · {a.name}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  required
                  value={vaccineName}
                  onChange={(e) => setVaccineName(e.target.value)}
                  placeholder={t("healthBreeding.vaccineName")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="date"
                  required
                  value={vaxDate}
                  onChange={(e) => setVaxDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="date"
                  value={nextDue}
                  onChange={(e) => setNextDue(e.target.value)}
                  aria-label={t("healthBreeding.nextDueDate")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={cost}
                  onChange={(e) => setCost(e.target.value)}
                  placeholder={t("healthBreeding.cost")}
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
                {items.map((v) => (
                  <div key={v.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="font-bold text-slate-900">
                      {v.animal_code} · {v.animal_name} — {v.vaccine_name}
                    </div>
                    <div className="text-xs text-slate-600">
                      {t("healthBreeding.vaccinationDate")}: {v.vaccination_date}
                      {v.next_due_date ? ` · ${t("healthBreeding.nextDueDate")}: ${v.next_due_date}` : ""}
                      {Number(v.cost) > 0 ? ` · ₹${v.cost}` : ""}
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

export function HealthRecordsScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [items, setItems] = useState<HealthRecordDto[]>([]);
  const [animalId, setAnimalId] = useState("");
  const [recordDate, setRecordDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [disease, setDisease] = useState("");
  const [symptoms, setSymptoms] = useState("");
  const [treatment, setTreatment] = useState("");
  const [cost, setCost] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [animalsResp, healthData] = await Promise.all([
        apiFetch<PaginatedAnimalsDto>("/animals?limit=100", {
          token: accessToken,
          farmId: activeFarmId,
        }),
        apiFetch<HealthRecordDto[]>("/health-records", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setAnimals(animalsResp.items);
      setItems(healthData);
      if (!animalId && animalsResp.items.length > 0) setAnimalId(animalsResp.items[0].id);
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
      await apiFetch<HealthRecordDto>("/health-records", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          animal_id: animalId,
          record_date: recordDate,
          disease_or_condition: disease,
          symptoms: symptoms.trim() || null,
          treatment_details: treatment.trim() || null,
          medical_cost: cost ? Number(cost) : 0,
        }),
      });
      setDisease("");
      setSymptoms("");
      setTreatment("");
      setCost("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.health")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form
              onSubmit={handleSubmit}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  required
                  value={animalId}
                  onChange={(e) => setAnimalId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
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
                  value={recordDate}
                  onChange={(e) => setRecordDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="text"
                  required
                  value={disease}
                  onChange={(e) => setDisease(e.target.value)}
                  placeholder={t("healthBreeding.disease")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="text"
                  value={symptoms}
                  onChange={(e) => setSymptoms(e.target.value)}
                  placeholder={t("healthBreeding.symptoms")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="text"
                  value={treatment}
                  onChange={(e) => setTreatment(e.target.value)}
                  placeholder={t("healthBreeding.treatment")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={cost}
                  onChange={(e) => setCost(e.target.value)}
                  placeholder={t("healthBreeding.cost")}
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
                {items.map((h) => (
                  <div key={h.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="flex items-center justify-between">
                      <div className="font-bold text-slate-900">
                        {h.animal_code} · {h.animal_name} — {h.disease_or_condition}
                      </div>
                      <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-bold text-green-800">
                        {t(`healthBreeding.recovery.${h.recovery_status}`)}
                      </span>
                    </div>
                    <div className="text-xs text-slate-600">
                      {h.record_date}
                      {h.symptoms ? ` · ${h.symptoms}` : ""}
                      {Number(h.medical_cost) > 0 ? ` · ₹${h.medical_cost}` : ""}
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
