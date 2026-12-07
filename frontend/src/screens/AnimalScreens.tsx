import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Archive, ArrowLeft, Plus, QrCode, Search, Upload } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type AnimalDto,
  type AnimalImageDto,
  type PaginatedAnimalsDto,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

const ANIMAL_TYPES: AnimalDto["animal_type"][] = ["cow", "buffalo", "goat", "sheep", "other"];

export function AnimalsListScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animals, setAnimals] = useState<AnimalDto[]>([]);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAnimals = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (typeFilter) params.set("animal_type", typeFilter);
      if (statusFilter) params.set("status", statusFilter);
      const query = params.toString();
      const resp = await apiFetch<PaginatedAnimalsDto>(
        `/animals${query ? `?${query}` : ""}`,
        { token: accessToken, farmId: activeFarmId },
      );
      setAnimals(resp.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, search, typeFilter, statusFilter, t]);

  useEffect(() => {
    void loadAnimals();
  }, [loadAnimals]);

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-slate-900">{t("screens.animals")}</h1>
          <Link
            to="/animals/new"
            className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white shadow-xs hover:bg-green-800"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            <span>{t("animals.addNew")}</span>
          </Link>
        </div>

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
            <div className="grid gap-3 rounded-2xl border border-green-100 bg-white p-4 sm:grid-cols-4">
              <div className="relative sm:col-span-2">
                <Search className="pointer-events-none absolute top-3.5 left-3.5 h-4 w-4 text-slate-400" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder={t("animals.searchPlaceholder")}
                  className="min-h-11 w-full rounded-xl border border-slate-200 pr-4 pl-10 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <select
                aria-label={t("animals.type")}
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm focus:border-green-600 focus:outline-none"
              >
                <option value="">{t("common.all")}</option>
                {ANIMAL_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {t(`animals.types.${type}`)}
                  </option>
                ))}
              </select>
              <select
                aria-label={t("animals.status")}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm focus:border-green-600 focus:outline-none"
              >
                <option value="">{t("common.all")}</option>
                <option value="active">{t("animals.statuses.active")}</option>
                <option value="sold">{t("animals.statuses.sold")}</option>
                <option value="deceased">{t("animals.statuses.deceased")}</option>
              </select>
            </div>

            {loading && <LoadingState />}
            {!loading && error && <ErrorState message={error} onRetry={() => void loadAnimals()} />}
            {!loading && !error && animals.length === 0 && (
              <EmptyState
                action={
                  <Link
                    to="/animals/new"
                    className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
                  >
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    <span>{t("animals.addNew")}</span>
                  </Link>
                }
              />
            )}

            {!loading && !error && animals.length > 0 && (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {animals.map((animal) => (
                  <div
                    key={animal.id}
                    className="flex flex-col justify-between rounded-2xl border border-green-100 bg-white p-5 shadow-xs"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-xs font-bold text-green-700">{animal.animal_code}</span>
                          <h2 className="text-lg font-bold text-slate-900">{animal.name}</h2>
                        </div>
                        <span className="rounded-full bg-green-100 px-2.5 py-1 text-xs font-semibold text-green-800">
                          {t(`animals.statuses.${animal.status}`)}
                        </span>
                      </div>
                      <p className="text-sm text-slate-600">
                        {t(`animals.types.${animal.animal_type}`)}
                        {animal.breed ? ` · ${animal.breed}` : ""}
                      </p>
                      {animal.ear_tag_number && (
                        <p className="text-xs text-slate-500">
                          {t("animals.earTag")}: {animal.ear_tag_number}
                        </p>
                      )}
                    </div>

                    <div className="mt-4 flex gap-2 border-t border-green-50 pt-3">
                      <Link
                        to={`/animals/${animal.id}`}
                        className="flex-1 rounded-xl bg-green-700 py-2.5 text-center text-xs font-bold text-white hover:bg-green-800"
                      >
                        {t("animals.viewDetails")}
                      </Link>
                      <Link
                        to={`/animals/${animal.id}/id-card`}
                        className="inline-flex items-center gap-1 rounded-xl border border-green-200 px-3 py-2.5 text-xs font-bold text-green-800 hover:bg-green-50"
                      >
                        <QrCode className="h-4 w-4" aria-hidden="true" />
                      </Link>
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

export function AddAnimalScreen() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [name, setName] = useState("");
  const [animalType, setAnimalType] = useState<AnimalDto["animal_type"]>("cow");
  const [breed, setBreed] = useState("");
  const [earTag, setEarTag] = useState("");
  const [dob, setDob] = useState("");
  const [gender, setGender] = useState<AnimalDto["gender"]>("female");
  const [weightKg, setWeightKg] = useState("");
  const [purchaseDate, setPurchaseDate] = useState("");
  const [purchasePrice, setPurchasePrice] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId) return;
    setError(null);
    setSaving(true);
    try {
      const created = await apiFetch<AnimalDto>("/animals", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          name,
          animal_type: animalType,
          breed: breed.trim() || null,
          ear_tag_number: earTag.trim() || null,
          date_of_birth: dob || null,
          gender,
          weight_kg: weightKg ? Number(weightKg) : null,
          purchase_date: purchaseDate || null,
          purchase_price: purchasePrice ? Number(purchasePrice) : null,
          notes: notes.trim() || null,
        }),
      });
      navigate(`/animals/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-2xl space-y-5">
        <div className="flex items-center gap-3">
          <Link to="/animals" className="rounded-xl border border-green-200 bg-white p-2.5 text-green-800">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">{t("screens.addAnimal")}</h1>
        </div>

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
          <form onSubmit={handleSubmit} className="space-y-4 rounded-3xl border border-green-100 bg-white p-6 shadow-xs">
            {error && (
              <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
                {error}
              </div>
            )}
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="an-name" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.name")} *
                </label>
                <input
                  id="an-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="an-type" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.type")} *
                </label>
                <select
                  id="an-type"
                  value={animalType}
                  onChange={(e) => setAnimalType(e.target.value as AnimalDto["animal_type"])}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                >
                  {ANIMAL_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {t(`animals.types.${type}`)}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="an-breed" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.breed")}
                </label>
                <input
                  id="an-breed"
                  type="text"
                  value={breed}
                  onChange={(e) => setBreed(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="an-tag" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.earTag")}
                </label>
                <input
                  id="an-tag"
                  type="text"
                  value={earTag}
                  onChange={(e) => setEarTag(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="an-gender" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.gender")}
                </label>
                <select
                  id="an-gender"
                  value={gender}
                  onChange={(e) => setGender(e.target.value as AnimalDto["gender"])}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                >
                  <option value="female">{t("animals.genders.female")}</option>
                  <option value="male">{t("animals.genders.male")}</option>
                </select>
              </div>
              <div>
                <label htmlFor="an-dob" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.dob")}
                </label>
                <input
                  id="an-dob"
                  type="date"
                  value={dob}
                  onChange={(e) => setDob(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="an-weight" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.weight")}
                </label>
                <input
                  id="an-weight"
                  type="number"
                  step="0.1"
                  min="1"
                  value={weightKg}
                  onChange={(e) => setWeightKg(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="an-price" className="mb-1.5 block text-sm font-semibold text-slate-700">
                  {t("animals.purchasePrice")}
                </label>
                <input
                  id="an-price"
                  type="number"
                  min="0"
                  step="0.01"
                  value={purchasePrice}
                  onChange={(e) => setPurchasePrice(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="an-pdate" className="mb-1.5 block text-sm font-semibold text-slate-700">
                {t("animals.purchaseDate")}
              </label>
              <input
                id="an-pdate"
                type="date"
                value={purchaseDate}
                onChange={(e) => setPurchaseDate(e.target.value)}
                className="min-h-12 w-full rounded-xl border border-slate-200 px-4 text-sm focus:border-green-600 focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="an-notes" className="mb-1.5 block text-sm font-semibold text-slate-700">
                {t("animals.notes")}
              </label>
              <textarea
                id="an-notes"
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="w-full rounded-xl border border-slate-200 p-3 text-sm focus:border-green-600 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={saving}
              className="min-h-12 w-full rounded-xl bg-green-700 px-6 py-3 text-sm font-bold text-white hover:bg-green-800 disabled:opacity-60"
            >
              {saving ? t("common.loading") : t("common.save")}
            </button>
          </form>
        )}
      </div>
    </AppShell>
  );
}

export function AnimalDetailsScreen() {
  const { id } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [animal, setAnimal] = useState<AnimalDto | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAnimal = useCallback(async () => {
    if (!accessToken || !activeFarmId || !id || id === "sample") return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<AnimalDto>(`/animals/${id}`, {
        token: accessToken,
        farmId: activeFarmId,
      });
      setAnimal(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, id, t]);

  useEffect(() => {
    void loadAnimal();
  }, [loadAnimal]);

  async function handlePhotoUpload(file: File | undefined) {
    if (!file || !accessToken || !activeFarmId || !animal) return;
    const form = new FormData();
    form.append("file", file);
    try {
      await apiFetch<AnimalImageDto>(`/animals/${animal.id}/images?is_primary=true`, {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: form,
      });
      await loadAnimal();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  async function handleArchive() {
    if (!accessToken || !activeFarmId || !animal) return;
    try {
      await apiFetch<AnimalDto>(`/animals/${animal.id}`, {
        method: "DELETE",
        token: accessToken,
        farmId: activeFarmId,
      });
      navigate("/animals");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Link to="/animals" className="rounded-xl border border-green-200 bg-white p-2.5 text-green-800">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            </Link>
            <h1 className="text-2xl font-bold text-slate-900">{t("screens.animalDetails")}</h1>
          </div>
          {animal && (
            <div className="flex gap-2">
              <Link
                to={`/animals/${animal.id}/id-card`}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-4 py-2 text-sm font-bold text-white"
              >
                <QrCode className="h-4 w-4" aria-hidden="true" />
                <span>{t("animals.openIdCard")}</span>
              </Link>
              <button
                type="button"
                onClick={() => void handleArchive()}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2 text-sm font-bold text-amber-800"
              >
                <Archive className="h-4 w-4" aria-hidden="true" />
                <span>{t("common.archive")}</span>
              </button>
            </div>
          )}
        </div>

        {!isAuthenticated || id === "sample" ? (
          <EmptyState
            title={isAuthenticated ? t("common.emptyTitle") : t("common.loginRequired")}
            action={
              <Link
                to={isAuthenticated ? "/animals" : "/login"}
                className="inline-flex min-h-11 items-center rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
              >
                {isAuthenticated ? t("screens.animals") : t("common.signIn")}
              </Link>
            }
          />
        ) : loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadAnimal()} />
        ) : (
          animal && (
            <div className="rounded-3xl border border-green-100 bg-white p-6 shadow-xs">
              <div className="grid gap-6 md:grid-cols-2">
                <div className="space-y-3">
                  <div className="text-xs font-bold text-green-700">{animal.animal_code}</div>
                  <h2 className="text-2xl font-extrabold text-slate-900">{animal.name}</h2>
                  <dl className="grid grid-cols-2 gap-3 pt-2 text-sm">
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.type")}</dt>
                      <dd className="font-semibold">{t(`animals.types.${animal.animal_type}`)}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.breed")}</dt>
                      <dd className="font-semibold">{animal.breed || "—"}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.earTag")}</dt>
                      <dd className="font-semibold">{animal.ear_tag_number || "—"}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.gender")}</dt>
                      <dd className="font-semibold">{t(`animals.genders.${animal.gender}`)}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.weight")}</dt>
                      <dd className="font-semibold">{animal.weight_kg ? `${animal.weight_kg} kg` : "—"}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-500">{t("animals.status")}</dt>
                      <dd className="font-semibold">{t(`animals.statuses.${animal.status}`)}</dd>
                    </div>
                  </dl>
                </div>

                <div className="space-y-3">
                  <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-green-200 bg-green-50 px-4 py-2 text-sm font-bold text-green-800 hover:bg-green-100">
                    <Upload className="h-4 w-4" aria-hidden="true" />
                    <span>{t("animals.photo")}</span>
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="sr-only"
                      onChange={(e) => void handlePhotoUpload(e.target.files?.[0])}
                    />
                  </label>
                  {animal.images.length > 0 && (
                    <div className="grid grid-cols-2 gap-3">
                      {animal.images.map((img) => (
                        <img
                          key={img.id}
                          src={img.image_url}
                          alt={animal.name}
                          className="h-36 w-full rounded-2xl border border-green-100 object-cover"
                        />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )
        )}
      </div>
    </AppShell>
  );
}
