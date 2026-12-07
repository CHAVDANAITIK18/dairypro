import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import {
  apiFetch,
  type AuthResponseDto,
  type FarmDto,
  type UserDto,
} from "../api/client";
import { setAppLanguage } from "../i18n";

interface StoredAuthState {
  accessToken: string;
  refreshToken: string;
  user: UserDto;
  farms: FarmDto[];
  activeFarmId: string | null;
}

interface AuthContextValue {
  user: UserDto | null;
  farms: FarmDto[];
  activeFarm: FarmDto | null;
  activeFarmId: string | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  applyAuthResponse: (resp: AuthResponseDto) => void;
  switchFarm: (farmId: string) => void;
  refreshFarms: () => Promise<void>;
  logout: () => Promise<void>;
}

const AUTH_STORAGE_KEY = "dairypro_auth_session";

function readStoredAuth(): StoredAuthState | null {
  try {
    if (typeof window === "undefined" || typeof window.localStorage?.getItem !== "function") {
      return null;
    }
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as StoredAuthState;
  } catch {
    return null;
  }
}

function writeStoredAuth(state: StoredAuthState | null): void {
  try {
    if (typeof window === "undefined" || typeof window.localStorage?.setItem !== "function") {
      return;
    }
    if (!state) {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
    } else {
      window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(state));
    }
  } catch {
    // Ignore storage quota/access issues
  }
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<StoredAuthState | null>(() => readStoredAuth());

  const applyAuthResponse = useCallback((resp: AuthResponseDto) => {
    const defaultFarm = resp.farms.find((f) => f.is_default) ?? resp.farms[0] ?? null;
    const nextState: StoredAuthState = {
      accessToken: resp.access_token,
      refreshToken: resp.refresh_token,
      user: resp.user,
      farms: resp.farms,
      activeFarmId: defaultFarm?.id ?? null,
    };
    setState(nextState);
    writeStoredAuth(nextState);
    setAppLanguage(resp.user.preferred_language);
  }, []);

  const switchFarm = useCallback((farmId: string) => {
    setState((prev) => {
      if (!prev) return prev;
      const next = { ...prev, activeFarmId: farmId };
      writeStoredAuth(next);
      return next;
    });
  }, []);

  const refreshFarms = useCallback(async () => {
    if (!state?.accessToken) return;
    const farms = await apiFetch<FarmDto[]>("/farms", { token: state.accessToken });
    setState((prev) => {
      if (!prev) return prev;
      const stillExists = farms.some((f) => f.id === prev.activeFarmId);
      const nextFarmId = stillExists ? prev.activeFarmId : (farms[0]?.id ?? null);
      const next = { ...prev, farms, activeFarmId: nextFarmId };
      writeStoredAuth(next);
      return next;
    });
  }, [state?.accessToken]);

  const logout = useCallback(async () => {
    if (state?.accessToken && state?.refreshToken) {
      try {
        await apiFetch<void>("/auth/logout", {
          method: "POST",
          token: state.accessToken,
          body: JSON.stringify({ refresh_token: state.refreshToken }),
        });
      } catch {
        // Clear local session regardless of network failure
      }
    }
    setState(null);
    writeStoredAuth(null);
  }, [state?.accessToken, state?.refreshToken]);

  const value = useMemo<AuthContextValue>(() => {
    const activeFarm =
      state?.farms.find((f) => f.id === state.activeFarmId) ?? state?.farms[0] ?? null;
    return {
      user: state?.user ?? null,
      farms: state?.farms ?? [],
      activeFarm,
      activeFarmId: activeFarm?.id ?? null,
      accessToken: state?.accessToken ?? null,
      isAuthenticated: Boolean(state?.accessToken && state?.user),
      applyAuthResponse,
      switchFarm,
      refreshFarms,
      logout,
    };
  }, [state, applyAuthResponse, switchFarm, refreshFarms, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
