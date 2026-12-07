import { useCallback, useEffect, useState } from "react";
import { Bell, CheckCheck, ExternalLink, MapPin, Phone, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type NearbyVetResponseDto,
  type NotificationListDto,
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

export function VeterinaryServicesScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [lat, setLat] = useState("21.5222");
  const [lng, setLng] = useState("70.4579");
  const [radiusKm, setRadiusKm] = useState("15");
  const [data, setData] = useState<NearbyVetResponseDto | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const searchVets = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await apiFetch<NearbyVetResponseDto>(
        `/veterinary/nearby?lat=${encodeURIComponent(lat)}&lng=${encodeURIComponent(lng)}&radius_km=${encodeURIComponent(radiusKm)}`,
        { token: accessToken, farmId: activeFarmId },
      );
      setData(resp);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, lat, lng, radiusKm, t]);

  useEffect(() => {
    void searchVets();
  }, [searchVets]);

  function handleUseGeolocation() {
    if (typeof navigator !== "undefined" && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition((pos) => {
        setLat(pos.coords.latitude.toFixed(6));
        setLng(pos.coords.longitude.toFixed(6));
      });
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.veterinary")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <div className="flex flex-wrap items-end gap-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
              <div className="grid flex-1 gap-3 sm:grid-cols-3">
                <input
                  type="number"
                  step="any"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                  aria-label="Latitude"
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  step="any"
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                  aria-label="Longitude"
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  min="1"
                  max="50"
                  value={radiusKm}
                  onChange={(e) => setRadiusKm(e.target.value)}
                  aria-label={t("services.radiusKm")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <button
                type="button"
                onClick={handleUseGeolocation}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-green-600 px-4 py-2 text-xs font-bold text-green-800"
              >
                <MapPin className="h-4 w-4" aria-hidden="true" />
                <span>{t("services.useMyLocation")}</span>
              </button>
              <button
                type="button"
                onClick={() => void searchVets()}
                className="min-h-11 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
              >
                {t("services.findNearbyVets")}
              </button>
            </div>

            {loading && <LoadingState />}
            {!loading && error && <ErrorState message={error} onRetry={() => void searchVets()} />}
            {!loading && !error && data?.status === "not_configured" && (
              <div className="rounded-3xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
                <h2 className="text-base font-bold">{t("services.mapsNotConfiguredTitle")}</h2>
                <p className="mt-1">{data.message}</p>
                {data.setup_instructions && (
                  <p className="mt-2 font-mono text-xs text-amber-800">{data.setup_instructions}</p>
                )}
              </div>
            )}
            {!loading && !error && data?.status === "ok" && data.results.length === 0 && (
              <EmptyState />
            )}
            {!loading && !error && data?.results && data.results.length > 0 && (
              <div className="grid gap-3 sm:grid-cols-2">
                {data.results.map((vet, idx) => (
                  <div key={`${vet.name}-${idx}`} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="font-bold text-slate-900">{vet.name}</div>
                    {vet.address && <div className="mt-1 text-xs text-slate-600">{vet.address}</div>}
                    <div className="mt-3 flex flex-wrap items-center gap-3 text-xs font-semibold">
                      {vet.distance_km !== null && (
                        <span className="rounded-full bg-green-50 px-2.5 py-1 text-green-800">
                          {vet.distance_km} km
                        </span>
                      )}
                      {vet.phone_number && (
                        <a href={`tel:${vet.phone_number}`} className="inline-flex items-center gap-1 text-green-700">
                          <Phone className="h-3.5 w-3.5" aria-hidden="true" />
                          {vet.phone_number}
                        </a>
                      )}
                      <a
                        href={vet.maps_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-green-700 hover:underline"
                      >
                        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                        {t("services.openInMaps")}
                      </a>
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

export function NotificationsScreen() {
  const { t } = useTranslation();
  const { accessToken, isAuthenticated } = useAuth();

  const [data, setData] = useState<NotificationListDto | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await apiFetch<NotificationListDto>("/notifications", { token: accessToken });
      setData(resp);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, t]);

  useEffect(() => {
    void loadNotifications();
  }, [loadNotifications]);

  async function handleRunSweep() {
    if (!accessToken) return;
    await apiFetch("/notifications/run-reminders", { method: "POST", token: accessToken });
    await loadNotifications();
  }

  async function handleMarkRead(id: string) {
    if (!accessToken) return;
    await apiFetch(`/notifications/${id}/read`, { method: "PATCH", token: accessToken });
    await loadNotifications();
  }

  async function handleMarkAllRead() {
    if (!accessToken) return;
    await apiFetch("/notifications/read-all", { method: "POST", token: accessToken });
    await loadNotifications();
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900">{t("screens.notifications")}</h1>
            {data && (
              <span className="rounded-full bg-green-100 px-3 py-0.5 text-xs font-bold text-green-800">
                {data.unread_count} {t("services.unread")}
              </span>
            )}
          </div>
          {isAuthenticated && (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => void handleRunSweep()}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-xl bg-green-700 px-4 py-2 text-xs font-bold text-white"
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{t("services.checkReminders")}</span>
              </button>
              <button
                type="button"
                onClick={() => void handleMarkAllRead()}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-green-600 bg-white px-4 py-2 text-xs font-bold text-green-800"
              >
                <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{t("services.markAllRead")}</span>
              </button>
            </div>
          )}
        </div>

        {!isAuthenticated ? (
          <LoginGate />
        ) : loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} onRetry={() => void loadNotifications()} />
        ) : !data || data.items.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="space-y-2.5">
            {data.items.map((n) => (
              <div
                key={n.id}
                className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 ${
                  n.is_read ? "border-slate-200 bg-white" : "border-green-300 bg-green-50/50"
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className="rounded-xl bg-green-100 p-2 text-green-800">
                    <Bell className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <div>
                    <div className="text-sm font-bold text-slate-900">{n.title}</div>
                    <div className="text-xs text-slate-600">{n.body}</div>
                  </div>
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={() => void handleMarkRead(n.id)}
                    className="rounded-xl border border-green-600 px-3 py-1.5 text-xs font-bold text-green-800"
                  >
                    {t("services.markRead")}
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
