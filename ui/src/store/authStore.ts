import { create } from "zustand";
import type { AuthTenant } from "../api_client/apiAuths";

type AuthStore = {
  tenant: AuthTenant | null;
  isAuthenticated: boolean;
  setSession: (tenant: AuthTenant) => void;
  clearSession: () => void;
};

export const useAuthStore = create<AuthStore>((set) => ({
  tenant: null,
  isAuthenticated: false,
  setSession: (tenant) => set({ tenant, isAuthenticated: true }),
  clearSession: () => set({ tenant: null, isAuthenticated: false }),
}));
