import { apiClient } from "./apiClient";
import type { LoginInput, SignupInput } from "../schemas/auth";

type SignupResponse = {
  status: "verification_required";
};

type VerifyEmailResponse = {
  status: "verified";
};

export type AuthTenant = {
  id: string;
  name: string;
};

export type LoginResponse = {
  status: "authenticated";
  tenant: AuthTenant;
};

export const apiAuths = {
  async signup(payload: SignupInput): Promise<SignupResponse> {
    const response = await apiClient.post<SignupResponse>("/api/auth/signup", payload);
    return response.data;
  },

  async verifyEmail(token: string): Promise<VerifyEmailResponse> {
    const response = await apiClient.post<VerifyEmailResponse>("/api/auth/verify", { token });
    return response.data;
  },

  async login(payload: LoginInput): Promise<LoginResponse> {
    const response = await apiClient.post<LoginResponse>("/api/auth/login", payload);
    return response.data;
  },
};
