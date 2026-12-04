import { create } from "zustand";
import type { AuthTenant } from "../api_client/apiAuths";

export type AuthStatus = "checking" | "authenticated" | "unauthenticated" | "unavailable";

type AuthStore = {
  tenant: AuthTenant | null;
  isAuthenticated: boolean;
  status: AuthStatus;
  setSession: (tenant: AuthTenant) => void;
  clearSession: () => void;
  setSessionUnavailable: () => void;
};

export const useAuthStore = create<AuthStore>((set) => ({
  tenant: null,
  isAuthenticated: false,
  status: "checking",
  setSession: (tenant) => set({ tenant, isAuthenticated: true, status: "authenticated" }),
  clearSession: () => set({ tenant: null, isAuthenticated: false, status: "unauthenticated" }),
  setSessionUnavailable: () => set({ tenant: null, isAuthenticated: false, status: "unavailable" }),
}));
