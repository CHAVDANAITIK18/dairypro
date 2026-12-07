import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { apiFetch, ApiError, type AuthResponseDto } from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { useAuth } from "../context/AuthContext";
import type { SupportedLanguage } from "../i18n";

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
          <h1 className="mb-6 text-2xl font-bold text-slate-900">{title}</h1>
          {children}
        </div>
      </main>
    </div>
  );
}

export function LoginScreen() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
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

  return (
    <AuthLayout title={t("screens.login")}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}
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

        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs font-semibold">
          <Link to="/forgot-password" className="text-green-700 hover:underline">
            {t("common.forgotPassword")}
          </Link>
          <Link to="/register" className="text-green-700 hover:underline">
            {t("auth.noAccount")}
          </Link>
        </div>
      </form>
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

        <div className="pt-2 text-center text-xs font-semibold">
          <Link to="/login" className="text-green-700 hover:underline">
            {t("auth.haveAccount")}
          </Link>
        </div>
      </form>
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
