import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  apiFetch,
  ApiError,
  type CustomerDto,
  type MilkSaleDto,
  type PaymentDto,
  type SalesReportsDto,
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

export function CustomersScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [customers, setCustomers] = useState<CustomerDto[]>([]);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [customerType, setCustomerType] = useState<CustomerDto["customer_type"]>("household");
  const [defaultRate, setDefaultRate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCustomers = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<CustomerDto[]>("/customers", {
        token: accessToken,
        farmId: activeFarmId,
      });
      setCustomers(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, t]);

  useEffect(() => {
    void loadCustomers();
  }, [loadCustomers]);

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId) return;
    setError(null);
    try {
      await apiFetch<CustomerDto>("/customers", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          name,
          phone: phone.trim() || null,
          customer_type: customerType,
          default_rate_per_litre: defaultRate ? Number(defaultRate) : null,
        }),
      });
      setName("");
      setPhone("");
      setDefaultRate("");
      await loadCustomers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.customers")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form
              onSubmit={handleAdd}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              <h2 className="text-base font-bold text-slate-900">{t("sales.addCustomer")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-4">
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={t("sales.customerName")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder={t("sales.phone")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <select
                  value={customerType}
                  onChange={(e) => setCustomerType(e.target.value as CustomerDto["customer_type"])}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  {(["household", "dairy_society", "shop", "hotel", "other"] as const).map((ct) => (
                    <option key={ct} value={ct}>
                      {t(`sales.customerTypes.${ct}`)}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="0"
                  step="0.5"
                  value={defaultRate}
                  onChange={(e) => setDefaultRate(e.target.value)}
                  placeholder={t("sales.defaultRate")}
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
            ) : customers.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {customers.map((c) => (
                  <div key={c.id} className="rounded-2xl border border-green-100 bg-white p-4">
                    <div className="font-bold text-slate-900">{c.name}</div>
                    <div className="text-xs text-slate-500">
                      {t(`sales.customerTypes.${c.customer_type}`)}
                      {c.phone ? ` · ${c.phone}` : ""}
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-2 border-t border-green-50 pt-2 text-xs">
                      <div>
                        <span className="text-slate-500">{t("sales.totalBilled")}</span>
                        <div className="font-bold">₹{c.total_billed}</div>
                      </div>
                      <div>
                        <span className="text-slate-500">{t("sales.paidAmount")}</span>
                        <div className="font-bold text-green-700">₹{c.total_paid}</div>
                      </div>
                      <div>
                        <span className="text-slate-500">{t("sales.outstanding")}</span>
                        <div className="font-bold text-amber-700">₹{c.outstanding_balance}</div>
                      </div>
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

export function MilkSalesScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [customers, setCustomers] = useState<CustomerDto[]>([]);
  const [sales, setSales] = useState<MilkSaleDto[]>([]);
  const [reports, setReports] = useState<SalesReportsDto | null>(null);
  const [customerId, setCustomerId] = useState("");
  const [saleDate, setSaleDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [session, setSession] = useState<"morning" | "evening" | "daily">("morning");
  const [qty, setQty] = useState("");
  const [rate, setRate] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [custData, salesData, repData] = await Promise.all([
        apiFetch<CustomerDto[]>("/customers", { token: accessToken, farmId: activeFarmId }),
        apiFetch<MilkSaleDto[]>("/milk-sales", { token: accessToken, farmId: activeFarmId }),
        apiFetch<SalesReportsDto>("/milk-sales/reports", {
          token: accessToken,
          farmId: activeFarmId,
        }),
      ]);
      setCustomers(custData);
      setSales(salesData);
      setReports(repData);
      if (!customerId && custData.length > 0) {
        setCustomerId(custData[0].id);
        if (custData[0].default_rate_per_litre && !rate) {
          setRate(custData[0].default_rate_per_litre);
        }
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, customerId, rate, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const previewTotal =
    qty && rate ? (Number(qty) * Number(rate)).toFixed(2) : "0.00";

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId || !customerId) return;
    setError(null);
    try {
      await apiFetch<MilkSaleDto>("/milk-sales", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          customer_id: customerId,
          sale_date: saleDate,
          session,
          quantity_litres: Number(qty),
          rate_per_litre: Number(rate),
        }),
      });
      setQty("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-slate-900">{t("screens.milkSales")}</h1>
          <div className="flex gap-2">
            <Link
              to="/customers"
              className="rounded-xl border border-green-200 bg-white px-4 py-2 text-xs font-bold text-green-800"
            >
              {t("screens.customers")}
            </Link>
            <Link
              to="/payments"
              className="rounded-xl bg-green-700 px-4 py-2 text-xs font-bold text-white"
            >
              {t("screens.payments")}
            </Link>
          </div>
        </div>

        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            {reports && (
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("sales.totalBilled")}</div>
                  <div className="text-lg font-extrabold">₹{reports.total_billed}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("sales.totalCollected")}</div>
                  <div className="text-lg font-extrabold text-green-700">₹{reports.total_collected}</div>
                </div>
                <div className="rounded-2xl border border-green-100 bg-white p-4">
                  <div className="text-xs text-slate-500">{t("sales.outstanding")}</div>
                  <div className="text-lg font-extrabold text-amber-700">₹{reports.total_outstanding}</div>
                </div>
              </div>
            )}

            <form
              onSubmit={handleSubmit}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              <h2 className="text-base font-bold text-slate-900">{t("sales.recordSale")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-5">
                <select
                  required
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm sm:col-span-2"
                >
                  <option value="">{t("sales.selectCustomer")}</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <input
                  type="date"
                  required
                  value={saleDate}
                  onChange={(e) => setSaleDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <select
                  value={session}
                  onChange={(e) => setSession(e.target.value as "morning" | "evening" | "daily")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="morning">{t("milk.morning")}</option>
                  <option value="evening">{t("milk.evening")}</option>
                  <option value="daily">{t("milk.daily")}</option>
                </select>
                <input
                  type="number"
                  required
                  min="0.1"
                  step="0.1"
                  value={qty}
                  onChange={(e) => setQty(e.target.value)}
                  placeholder={t("milk.quantity")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <input
                  type="number"
                  required
                  min="0"
                  step="0.5"
                  value={rate}
                  onChange={(e) => setRate(e.target.value)}
                  placeholder={t("sales.ratePerLitre")}
                  className="min-h-11 w-40 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <span className="rounded-xl bg-green-50 px-3 py-2 text-sm font-bold text-green-800">
                  {t("sales.totalAmount")}: ₹{previewTotal}
                </span>
                <button
                  type="submit"
                  className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  <span>{t("common.save")}</span>
                </button>
              </div>
            </form>

            {loading ? (
              <LoadingState />
            ) : sales.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {sales.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-green-100 bg-white p-4"
                  >
                    <div>
                      <div className="font-bold text-slate-900">
                        {s.customer_name} · {s.quantity_litres} L × ₹{s.rate_per_litre} = ₹{s.total_amount}
                      </div>
                      <div className="text-xs text-slate-500">
                        {s.sale_date} · {t("sales.paidAmount")}: ₹{s.paid_amount}
                      </div>
                    </div>
                    <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-bold text-green-800">
                      {t(`sales.statuses.${s.payment_status}`)}
                    </span>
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

export function PaymentsScreen() {
  const { t } = useTranslation();
  const { accessToken, activeFarmId, isAuthenticated } = useAuth();

  const [customers, setCustomers] = useState<CustomerDto[]>([]);
  const [sales, setSales] = useState<MilkSaleDto[]>([]);
  const [payments, setPayments] = useState<PaymentDto[]>([]);
  const [customerId, setCustomerId] = useState("");
  const [saleId, setSaleId] = useState("");
  const [paymentDate, setPaymentDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState<PaymentDto["payment_method"]>("cash");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!accessToken || !activeFarmId) return;
    setLoading(true);
    setError(null);
    try {
      const [custData, salesData, payData] = await Promise.all([
        apiFetch<CustomerDto[]>("/customers", { token: accessToken, farmId: activeFarmId }),
        apiFetch<MilkSaleDto[]>("/milk-sales", { token: accessToken, farmId: activeFarmId }),
        apiFetch<PaymentDto[]>("/payments", { token: accessToken, farmId: activeFarmId }),
      ]);
      setCustomers(custData);
      setSales(salesData.filter((s) => s.payment_status !== "paid"));
      setPayments(payData);
      if (!customerId && custData.length > 0) {
        setCustomerId(custData[0].id);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeFarmId, customerId, t]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!accessToken || !activeFarmId || !customerId) return;
    setError(null);
    try {
      await apiFetch<PaymentDto>("/payments", {
        method: "POST",
        token: accessToken,
        farmId: activeFarmId,
        body: JSON.stringify({
          customer_id: customerId,
          milk_sale_id: saleId || null,
          payment_date: paymentDate,
          amount: Number(amount),
          payment_method: method,
        }),
      });
      setAmount("");
      setSaleId("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("common.errorTitle"));
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <h1 className="text-2xl font-bold text-slate-900">{t("screens.payments")}</h1>
        {!isAuthenticated ? (
          <LoginGate />
        ) : (
          <>
            <form
              onSubmit={handleSubmit}
              className="space-y-3 rounded-3xl border border-green-100 bg-white p-5 shadow-xs"
            >
              <h2 className="text-base font-bold text-slate-900">{t("sales.recordPayment")}</h2>
              {error && <ErrorState message={error} />}
              <div className="grid gap-3 sm:grid-cols-4">
                <select
                  required
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="">{t("sales.selectCustomer")}</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <select
                  value={saleId}
                  onChange={(e) => setSaleId(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  <option value="">{t("sales.linkedSale")}</option>
                  {sales
                    .filter((s) => !customerId || s.customer_id === customerId)
                    .map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.sale_date} · ₹{s.total_amount} (Paid ₹{s.paid_amount})
                      </option>
                    ))}
                </select>
                <input
                  type="date"
                  required
                  value={paymentDate}
                  onChange={(e) => setPaymentDate(e.target.value)}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
                <input
                  type="number"
                  required
                  min="1"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder={t("sales.amount")}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                />
              </div>
              <div className="flex flex-wrap gap-3">
                <select
                  value={method}
                  onChange={(e) => setMethod(e.target.value as PaymentDto["payment_method"])}
                  className="min-h-11 rounded-xl border border-slate-200 px-3 text-sm"
                >
                  {(["cash", "upi", "bank_transfer", "other"] as const).map((m) => (
                    <option key={m} value={m}>
                      {t(`sales.methods.${m}`)}
                    </option>
                  ))}
                </select>
                <button
                  type="submit"
                  className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-green-700 px-5 py-2.5 text-sm font-bold text-white"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  <span>{t("common.save")}</span>
                </button>
              </div>
            </form>

            {loading ? (
              <LoadingState />
            ) : payments.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="space-y-2.5">
                {payments.map((p) => (
                  <div
                    key={p.id}
                    className="flex items-center justify-between rounded-2xl border border-green-100 bg-white p-4"
                  >
                    <div>
                      <div className="font-bold text-slate-900">
                        {p.customer_name} · ₹{p.amount}
                      </div>
                      <div className="text-xs text-slate-500">
                        {p.payment_date} · {t(`sales.methods.${p.payment_method}`)}
                      </div>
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
