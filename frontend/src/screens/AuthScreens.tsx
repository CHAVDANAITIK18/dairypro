import { useEffect, useRef, useState, type FormEvent } from "react";
import { KeyRound, Smartphone } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { apiFetch, ApiError, type AuthResponseDto } from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { useAuth } from "../context/AuthContext";
import type { SupportedLanguage } from "../i18n";

interface AuthProvidersDto {
  google_enabled: boolean;
  google_client_id: string | null;
  otp_delivery_mode: "dev_console" | "gateway";
  sms_enabled?: boolean;
  sms_provider?: string | null;
}

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (cfg: {
            client_id: string;
            callback: (resp: { credential?: string }) => void;
          }) => void;
          renderButton: (
            parent: HTMLElement,
            options: {
              type?: "standard" | "icon";
              theme?: "outline" | "filled_blue" | "filled_black";
              size?: "large" | "medium" | "small";
              text?: "signin_with" | "signup_with" | "continue_with" | "signin";
              shape?: "rectangular" | "pill" | "circle" | "square";
              width?: number;
            },
          ) => void;
          prompt: () => void;
        };
      };
    };
  }
}

function AuthLayout({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-br from-white via-[#F4FAF6] to-green-50 p-4 sm:p-6">
      <header className="mx-auto flex w-full max-w-md items-center justify-between py-2">
        <Link to="/welcome">
          <BrandLogo size="sm" />
        </Link>
        <LanguageSwitcher compact />
      </header>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-6">
        <div className="rounded-3xl border border-green-100 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="mb-5 text-2xl font-bold text-slate-900">{title}</h1>
          {children}
        </div>
      </main>
    </div>
  );
}

function GoogleContinueSection({ clientId }: { clientId?: string | null }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();
  const [googleClientId, setGoogleClientId] = useState<string | null>(
    clientId ?? (import.meta.env.VITE_GOOGLE_CLIENT_ID || null),
  );
  const [gsiReady, setGsiReady] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const buttonRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (clientId) {
      setGoogleClientId(clientId);
      return;
    }
    void apiFetch<AuthProvidersDto>("/auth/providers")
      .then((res) => {
        if (res.google_enabled && res.google_client_id) {
          setGoogleClientId(res.google_client_id);
        }
      })
      .catch(() => {
        // Keep env fallback if API unreachable in static/unit render
      });
  }, [clientId]);

  useEffect(() => {
    if (!googleClientId || !buttonRef.current) return;

    const mountGoogleButton = () => {
      const gid = window.google?.accounts?.id;
      const container = buttonRef.current;
      if (!gid || !container) return;

      const lang = (i18n.language || "gu").split("-")[0] as SupportedLanguage;
      gid.initialize({
        client_id: googleClientId,
        callback: (resp) => {
          if (!resp.credential) return;
          setNotice(null);
          void apiFetch<AuthResponseDto>("/auth/google", {
            method: "POST",
            body: JSON.stringify({
              id_token: resp.credential,
              preferred_language: lang,
            }),
          })
            .then((authResp) => {
              applyAuthResponse(authResp);
              navigate("/");
            })
            .catch((err) => {
              setNotice(err instanceof ApiError ? err.message : t("common.errorTitle"));
            });
        },
      });
      container.innerHTML = "";
      gid.renderButton(container, {
        type: "standard",
        theme: "outline",
        size: "large",
        text: "continue_with",
        shape: "pill",
        width: 320,
      });
      setGsiReady(true);
    };

    if (window.google?.accounts?.id) {
      mountGoogleButton();
      return;
    }

    const existing = document.querySelector<HTMLScriptElement>('script[src="https://accounts.google.com/gsi/client"]');
    if (existing) {
      existing.addEventListener("load", mountGoogleButton, { once: true });
      return;
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = mountGoogleButton;
    document.head.appendChild(script);
  }, [applyAuthResponse, googleClientId, i18n.language, navigate, t]);

  function handleFallbackGoogleClick() {
    setNotice(null);
    if (!googleClientId) {
      setNotice(t("auth.googleNotConfigured"));
      return;
    }
    const gid = window.google?.accounts?.id;
    if (gid) {
      gid.prompt();
    } else {
      setNotice(t("common.loading"));
    }
  }

  return (
    <div className="mt-5 space-y-3">
      <div className="relative flex items-center justify-center">
        <div className="h-px w-full bg-slate-200" />
        <span className="bg-white px-3 text-xs font-semibold text-slate-400">
          {t("auth.orDivider")}
        </span>
      </div>

      {googleClientId && (
        <div ref={buttonRef} className={gsiReady ? "flex min-h-11 justify-center" : "hidden"} />
      )}

      {(!googleClientId || !gsiReady) && (
        <button
          type="button"
          onClick={handleFallbackGoogleClick}
          className="flex min-h-12 w-full items-center justify-center gap-2.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-800 shadow-xs transition hover:bg-slate-50"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="#4285F4"
              d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"
            />
            <path
              fill="#FBBC05"
              d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"
            />
          </svg>
          <span>{t("auth.continueWithGoogle")}</span>
        </button>
      )}

      {notice && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs font-medium text-amber-900">
          {notice}
        </div>
      )}
    </div>
  );
}

export function LoginScreen() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();

  const [mode, setMode] = useState<"otp" | "password">("otp");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [otpCode, setOtpCode] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);
  const [fullName, setFullName] = useState("");
  const [farmName, setFarmName] = useState("");
  const [villageCity, setVillageCity] = useState("");
  const [district, setDistrict] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handlePasswordSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await apiFetch<AuthResponseDto>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ identifier, password }),
      });
      applyAuthResponse(resp);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  async function handleSendOtp(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await apiFetch<{ sent: boolean; dev_otp?: string | null }>("/auth/otp/request", {
        method: "POST",
        body: JSON.stringify({ identifier, purpose: "login" }),
      });
      setDevOtp(resp.dev_otp ?? null);
      setOtpSent(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  async function handleOtpLogin(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const lang = (i18n.language || "gu").split("-")[0] as SupportedLanguage;
      const resp = await apiFetch<AuthResponseDto>("/auth/otp/login", {
        method: "POST",
        body: JSON.stringify({
          identifier,
          otp_code: otpCode,
          full_name: fullName.trim() || null,
          farm_name: farmName.trim() || null,
          village_city: villageCity.trim() || null,
          district: district.trim() || null,
          preferred_language: lang,
        }),
      });
      applyAuthResponse(resp);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title={t("screens.login")}>
      <div className="mb-5 grid grid-cols-2 gap-2 rounded-2xl bg-green-50 p-1">
        <button
          type="button"
          onClick={() => {
            setMode("otp");
            setError(null);
          }}
          className={`flex min-h-10 items-center justify-center gap-1.5 rounded-xl text-xs font-bold transition ${
            mode === "otp" ? "bg-green-700 text-white shadow-xs" : "text-green-900"
          }`}
        >
          <Smartphone className="h-4 w-4" aria-hidden="true" />
          <span>{t("auth.otpLoginTab")}</span>
        </button>
        <button
          type="button"
          onClick={() => {
            setMode("password");
            setError(null);
          }}
          className={`flex min-h-10 items-center justify-center gap-1.5 rounded-xl text-xs font-bold transition ${
            mode === "password" ? "bg-green-700 text-white shadow-xs" : "text-green-900"
          }`}
        >
          <KeyRound className="h-4 w-4" aria-hidden="true" />
          <span>{t("auth.passwordLoginTab")}</span>
        </button>
      </div>

      {error && (
        <div role="alert" className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {mode === "otp" ? (
        !otpSent ? (
          <form onSubmit={handleSendOtp} className="space-y-4">
            <div>
              <label htmlFor="otp-identifier" className="mb-1.5 block text-sm font-semibold text-slate-700">
                {t("auth.identifier")}
              </label>
              <input
                id="otp-identifier"
                type="text"
                required
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder={t("auth.identifierPlaceholder")}
                className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white shadow-xs transition hover:bg-green-800 disabled:opacity-60"
            >
              {loading ? t("common.loading") : t("auth.sendOtp")}
            </button>
          </form>
        ) : (
          <form onSubmit={handleOtpLogin} className="space-y-4">
            {devOtp && (
              <div className="rounded-xl border border-green-200 bg-green-50 p-3 text-xs font-semibold text-green-800">
                {t("auth.devOtpNotice")}: <span className="font-mono text-sm">{devOtp}</span>
              </div>
            )}
            <div>
              <label htmlFor="otp-code" className="mb-1.5 block text-sm font-semibold text-slate-700">
                {t("auth.otpCode")}
              </label>
              <input
                id="otp-code"
                type="text"
                required
                minLength={6}
                maxLength={6}
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                placeholder="123456"
                className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm tracking-widest focus:border-green-600 focus:outline-none"
              />
            </div>

            <div className="space-y-2.5 rounded-2xl border border-green-100 bg-[#F9FCFA] p-3.5">
              <div className="text-xs font-bold text-green-900">{t("auth.newFarmerOptional")}</div>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder={t("auth.fullName")}
                className="min-h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-xs"
              />
              <input
                type="text"
                value={farmName}
                onChange={(e) => setFarmName(e.target.value)}
                placeholder={t("auth.farmName")}
                className="min-h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-xs"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={villageCity}
                  onChange={(e) => setVillageCity(e.target.value)}
                  placeholder={t("auth.villageCity")}
                  className="min-h-10 rounded-xl border border-slate-200 bg-white px-3 text-xs"
                />
                <input
                  type="text"
                  value={district}
                  onChange={(e) => setDistrict(e.target.value)}
                  placeholder={t("auth.district")}
                  className="min-h-10 rounded-xl border border-slate-200 bg-white px-3 text-xs"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white shadow-xs transition hover:bg-green-800 disabled:opacity-60"
            >
              {loading ? t("common.loading") : t("auth.verifyAndContinue")}
            </button>
            <button
              type="button"
              onClick={() => {
                setOtpSent(false);
                setOtpCode("");
                setDevOtp(null);
                setError(null);
              }}
              className="w-full py-1 text-center text-xs font-semibold text-green-700 hover:underline"
            >
              {t("auth.changeMobile")}
            </button>
          </form>
        )
      ) : (
        <form onSubmit={handlePasswordSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-identifier" className="mb-1.5 block text-sm font-semibold text-slate-700">
              {t("auth.identifier")}
            </label>
            <input
              id="login-identifier"
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={t("auth.identifierPlaceholder")}
              className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="login-password" className="mb-1.5 block text-sm font-semibold text-slate-700">
              {t("auth.password")}
            </label>
            <input
              id="login-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white shadow-xs transition hover:bg-green-800 disabled:opacity-60"
          >
            {loading ? t("common.loading") : t("common.signIn")}
          </button>
        </form>
      )}

      <GoogleContinueSection />

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 pt-2 text-xs font-semibold">
        <Link to="/forgot-password" className="text-green-700 hover:underline">
          {t("common.forgotPassword")}
        </Link>
        <Link to="/register" className="text-green-700 hover:underline">
          {t("auth.noAccount")}
        </Link>
      </div>
    </AuthLayout>
  );
}

export function RegisterScreen() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();

  const [fullName, setFullName] = useState("");
  const [mobileNumber, setMobileNumber] = useState("");
  const [email, setEmail] = useState("");
  const [farmName, setFarmName] = useState("");
  const [villageCity, setVillageCity] = useState("");
  const [district, setDistrict] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const lang = (i18n.language || "gu").split("-")[0] as SupportedLanguage;
      const resp = await apiFetch<AuthResponseDto>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          mobile_number: mobileNumber.trim() || null,
          email: email.trim() || null,
          farm_name: farmName.trim() || t("common.defaultFarmLabel"),
          village_city: villageCity.trim() || null,
          district: district.trim() || null,
          password,
          preferred_language: lang,
        }),
      });
      applyAuthResponse(resp);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title={t("screens.register")}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}
        <div>
          <label htmlFor="reg-name" className="mb-1.5 block text-sm font-semibold text-slate-700">
            {t("auth.fullName")}
          </label>
          <input
            id="reg-name"
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="reg-mobile" className="mb-1.5 block text-sm font-semibold text-slate-700">
            {t("auth.mobileNumber")}
          </label>
          <input
            id="reg-mobile"
            type="tel"
            value={mobileNumber}
            onChange={(e) => setMobileNumber(e.target.value)}
            placeholder="9876543210"
            className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="reg-email" className="mb-1.5 block text-sm font-semibold text-slate-700">
            {t("auth.email")}
          </label>
          <input
            id="reg-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="reg-farm" className="mb-1.5 block text-sm font-semibold text-slate-700">
            {t("auth.farmName")}
          </label>
          <input
            id="reg-farm"
            type="text"
            value={farmName}
            onChange={(e) => setFarmName(e.target.value)}
            placeholder={t("common.defaultFarmLabel")}
            className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <input
            type="text"
            value={villageCity}
            onChange={(e) => setVillageCity(e.target.value)}
            placeholder={t("auth.villageCity")}
            className="min-h-12 rounded-xl border border-slate-200 px-3.5 text-sm focus:border-green-600 focus:outline-none"
          />
          <input
            type="text"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            placeholder={t("auth.district")}
            className="min-h-12 rounded-xl border border-slate-200 px-3.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="reg-password" className="mb-1.5 block text-sm font-semibold text-slate-700">
            {t("auth.password")}
          </label>
          <input
            id="reg-password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white shadow-xs transition hover:bg-green-800 disabled:opacity-60"
        >
          {loading ? t("common.loading") : t("common.createAccount")}
        </button>
      </form>

      <GoogleContinueSection />

      <div className="mt-4 pt-2 text-center text-xs font-semibold">
        <Link to="/login" className="text-green-700 hover:underline">
          {t("auth.haveAccount")}
        </Link>
      </div>
    </AuthLayout>
  );
}

export function ForgotPasswordScreen() {
  const { t } = useTranslation();
  const [identifier, setIdentifier] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleRequestOtp(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await apiFetch<{ sent: boolean; dev_otp?: string | null }>("/auth/otp/request", {
        method: "POST",
        body: JSON.stringify({ identifier, purpose: "password_reset" }),
      });
      setDevOtp(resp.dev_otp ?? null);
      setStep("reset");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  async function handleReset(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await apiFetch<{ reset: boolean }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({
          identifier,
          otp_code: otpCode,
          new_password: newPassword,
        }),
      });
      setStep("done");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title={t("screens.forgotPassword")}>
      {error && (
        <div role="alert" className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {step === "request" && (
        <form onSubmit={handleRequestOtp} className="space-y-4">
          <div>
            <label htmlFor="fp-id" className="mb-1.5 block text-sm font-semibold text-slate-700">
              {t("auth.identifier")}
            </label>
            <input
              id="fp-id"
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={t("auth.identifierPlaceholder")}
              className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white hover:bg-green-800"
          >
            {loading ? t("common.loading") : t("auth.sendOtp")}
          </button>
        </form>
      )}

      {step === "reset" && (
        <form onSubmit={handleReset} className="space-y-4">
          {devOtp && (
            <div className="rounded-xl border border-green-200 bg-green-50 p-3 text-xs font-semibold text-green-800">
              {t("auth.devOtpNotice")}: <span className="font-mono text-sm">{devOtp}</span>
            </div>
          )}
          <div>
            <label htmlFor="fp-otp" className="mb-1.5 block text-sm font-semibold text-slate-700">
              {t("auth.otpCode")}
            </label>
            <input
              id="fp-otp"
              type="text"
              required
              minLength={6}
              maxLength={6}
              value={otpCode}
              onChange={(e) => setOtpCode(e.target.value)}
              className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="fp-newpw" className="mb-1.5 block text-sm font-semibold text-slate-700">
              {t("auth.newPassword")}
            </label>
            <input
              id="fp-newpw"
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="min-h-12 w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-green-600 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="min-h-12 w-full rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white hover:bg-green-800"
          >
            {loading ? t("common.loading") : t("auth.resetPassword")}
          </button>
        </form>
      )}

      {step === "done" && (
        <div className="space-y-4 text-center">
          <p className="rounded-xl bg-green-50 p-4 text-sm font-semibold text-green-800">
            {t("auth.passwordResetSuccess")}
          </p>
          <Link
            to="/login"
            className="inline-flex min-h-12 w-full items-center justify-center rounded-xl bg-green-700 px-5 py-3 text-sm font-bold text-white hover:bg-green-800"
          >
            {t("common.signIn")}
          </Link>
        </div>
      )}
    </AuthLayout>
  );
}
