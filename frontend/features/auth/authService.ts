import { apiClient } from "@/services/api";

export interface LoginPayload {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterPayload {
  fullName: string;
  email: string;
  password: string;
}

export interface AuthResponse {
  message?: string;
  access_token?: string;
  token_type?: string;
  user?: {
    id: number;
    email: string;
    is_active: boolean;
  };
}

export const authService = {
  /**
   * Submit credentials to the login endpoint.
   */
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const response = await apiClient.post<AuthResponse>("/auth/login", payload);
    return response.data;
  },

  /**
   * Submit new user registration.
   */
  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const response = await apiClient.post<AuthResponse>("/auth/register", payload);
    return response.data;
  },

  /**
   * Check whether Google OAuth is actively configured.
   */
  isGoogleConfigured(): boolean {
    const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
    return Boolean(clientId && clientId !== "your-google-client-id");
  },
};
