import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Printer, RefreshCw, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";

import { apiFetch, ApiError, type DigitalIdCardDto } from "../api/client";
import { AppShell } from "../components/AppShell";
import { BrandLogo } from "../components/BrandLogo";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";
import { useAuth } from "../context/AuthContext";

function IdCardRenderer({
  card,
  onRotateQr,
}: {
  card: DigitalIdCardDto;
  onRotateQr?: () => void;
}) {
  const { t } = useTranslation();

  return (
    <div className="space-y-6">
      <div className="overflow-hidden rounded-3xl border-2 border-green-700 bg-white shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-3 bg-green-700 px-6 py-4 text-white">
          <div>
            <div className="text-lg font-bold">{t("screens.digitalIdCard")}</div>
            <div className="text-xs text-green-100">{t("brand.tagline")}</div>
          </div>
          <span className="rounded-full bg-white px-3.5 py-1 text-xs font-extrabold text-green-800">
            {card.animal_code}
          </span>
        </div>

        <div className="grid gap-6 p-6 md:grid-cols-[1fr_200px]">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              {card.photo_url && (
                <img
                  src={card.photo_url}
                  alt={card.name}
                  className="h-16 w-16 rounded-2xl border border-green-100 object-cover"
                />
              )}
              <div>
                <h2 className="text-2xl font-extrabold text-slate-900">{card.name}</h2>
                <p className="text-sm font-semibold text-green-700">
                  {t(`animals.types.${card.animal_type}`)}
                  {card.breed ? ` · ${card.breed}` : ""}
                </p>
              </div>
            </div>

            <div className="inline-flex items-center gap-1.5 rounded-full bg-green-50 px-3 py-1 text-xs font-bold text-green-800">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>
                {card.access_level === "owner"
                  ? t("idCard.ownerFullAccess")
                  : t("idCard.publicVerified")}
              </span>
            </div>

            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-xs text-slate-500">{t("animals.earTag")}</dt>
                <dd className="font-semibold">{card.ear_tag_number || card.animal_code}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">{t("animals.dob")}</dt>
                <dd className="font-semibold">{card.date_of_birth || "—"}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">{t("idCard.ownerLabel")}</dt>
                <dd className="font-semibold">{card.owner_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">{t("auth.farmName")}</dt>
                <dd className="font-semibold">{card.farm_name}</dd>
              </div>
              {card.owner_mobile && (
                <div>
                  <dt className="text-xs text-slate-500">{t("auth.mobileNumber")}</dt>
                  <dd className="font-semibold">{card.owner_mobile}</dd>
                </div>
              )}
              {card.purchase_price && (
                <div>
                  <dt className="text-xs text-slate-500">{t("animals.purchasePrice")}</dt>
                  <dd className="font-semibold">₹{card.purchase_price}</dd>
                </div>
              )}
            </dl>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl border border-green-100 bg-[#F9FCFA] p-3 text-xs">
                <div className="font-bold text-green-900">{t("idCard.milkSummary")}</div>
                <div className="mt-1 text-slate-700">
                  {card.milk_summary.total_litres} L ({card.milk_summary.last_30_days_litres} L / 30d)
                </div>
              </div>
              <div className="rounded-2xl border border-green-100 bg-[#F9FCFA] p-3 text-xs">
                <div className="font-bold text-green-900">{t("idCard.healthSummary")}</div>
                <div className="mt-1 text-slate-700">
                  {card.health_summary.total_vaccinations} vaccines ·{" "}
                  {card.health_summary.total_health_records} logs
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-col items-center justify-center rounded-2xl border border-green-100 bg-[#F9FCFA] p-4">
            <div
              className="h-40 w-40 [&>svg]:h-full [&>svg]:w-full"
              dangerouslySetInnerHTML={{ __html: card.qr_svg }}
            />
            <Link
              to={`/card/${card.qr_token}`}
              className="mt-2 text-xs font-semibold text-green-700 hover:underline"
            >
              {t("idCard.openPublicCard")}
            </Link>
          </div>
        </div>
      </div>

      <div className="no-print flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
        >
          <Printer className="h-4 w-4" aria-hidden="true" />
          <span>{t("idCard.printCard")}</span>
        </button>
        {onRotateQr && (
          <button
            type="button"
            onClick={onRotateQr}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-green-600 bg-white px-5 py-2.5 text-sm font-bold text-green-800"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            <span>{t("idCard.rotateQr")}</span>
          </button>
        )}
      </div>

      {card.history.length > 0 && (
        <section className="rounded-3xl border border-green-100 bg-white p-5 shadow-xs">
          <h3 className="mb-3 text-base font-bold text-slate-900">{t("idCard.fullHistory")}</h3>
          <div className="space-y-2">
            {card.history.map((item, idx) => (
              <div
                key={`${item.category}-${item.event_date}-${idx}`}
                className="flex items-center justify-between rounded-xl border border-green-50 p-3 text-xs"
              >
                <div>
                  <span className="font-bold text-slate-900">{item.title}</span>
                  {item.details && <span className="ml-2 text-slate-500">· {item.details}</span>}
                </div>
                <span className="font-semibold text-slate-600">{item.event_date}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

export function DigitalIdCardScreen() {
  const { id } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [card, setCard] = useState<DigitalIdCardDto | null>(null);
  const [lookupToken, setLookupToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCard = useCallback(async () => {
    if (!accessToken || !activeFarmId || !id || id === "sample") return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<DigitalIdCardDto>(`/animals/${id}/id-card`, {
        token: accessToken,
        farmId: activeFarmId,
      });
      setCard(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, id, t]);

  useEffect(() => {
    void loadCard();
  }, [loadCard]);

  async function handleRotate() {
    if (!accessToken || !activeFarmId || !id) return;
    try {
      const updated = await apiFetch<DigitalIdCardDto>(`/animals/${id}/id-card/rotate-qr`, {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
      });
      setCard(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="no-print flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Link to="/animals" className="rounded-xl border border-green-200 bg-white p-2.5 text-green-800">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            </Link>
            <h1 className="text-2xl font-bold text-slate-900">{t("screens.digitalIdCard")}</h1>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (lookupToken.trim()) navigate(`/card/${lookupToken.trim()}`);
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={lookupToken}
              onChange={(e) => setLookupToken(e.target.value)}
              placeholder={t("idCard.scanLookupPlaceholder")}
              className="min-h-10 rounded-xl border border-slate-200 bg-white px-3 text-xs"
            />
            <button
              type="submit"
              className="rounded-xl bg-green-700 px-3 py-2 text-xs font-bold text-white"
            >
              {t("idCard.openPublicCard")}
            </button>
          </form>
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
          <ErrorState message={error} onRetry={() => void loadCard()} />
        ) : (
          card && <IdCardRenderer card={card} onRotateQr={() => void handleRotate()} />
        )}
      </div>
    </AppShell>
  );
}

export function PublicIdCardScreen() {
  const { qrToken } = useParams();
  const { t } = useTranslation();
  const { accessToken } = useAuth();

  const [card, setCard] = useState<DigitalIdCardDto | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!qrToken) return;
    setLoading(true);
    setError(null);
    void apiFetch<DigitalIdCardDto>(`/id-card/${qrToken}`, { token: accessToken })
      .then(setCard)
      .catch((err) => setError(err instanceof ApiError ? err.message : t("common.errorTitle")))
      .finally(() => setLoading(false));
  }, [qrToken, accessToken, t]);

  return (
    <div className="min-h-screen bg-[#F4FAF6] p-4 sm:p-6">
      <header className="no-print mx-auto mb-6 flex max-w-4xl items-center justify-between">
        <Link to="/">
          <BrandLogo size="sm" />
        </Link>
        <LanguageSwitcher compact />
      </header>
      <main className="mx-auto max-w-4xl">
        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} />
        ) : (
          card && <IdCardRenderer card={card} />
        )}
      </main>
    </div>
  );
}
