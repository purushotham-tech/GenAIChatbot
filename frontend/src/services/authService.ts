
import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8000/api/v1";

const API_URL = `${API_BASE_URL}/auth`;

export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface UserDetails {
  id: string;
  name: string;
  email: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

// Register user
export const registerUser = async (data: RegisterRequest) => {
  const response = await axios.post(
    `${API_URL}/register`,
    data
  );

  return response.data;
};

// Login user
export const loginUser = async (
  data: LoginRequest
): Promise<TokenResponse> => {
  const response = await axios.post<TokenResponse>(
    `${API_URL}/login`,
    data,
    {
      withCredentials: true,
    }
  );

  return response.data;
};

// Refresh access token
export const refreshAccessToken = async (): Promise<TokenResponse> => {
  const response = await axios.post<TokenResponse>(
    `${API_URL}/refresh`,
    {},
    {
      withCredentials: true,
    }
  );

  return response.data;
};

// Logout user
export const logoutUser = async (): Promise<void> => {
  await axios.post(
    `${API_URL}/logout`,
    {},
    {
      withCredentials: true,
    }
  );
};

// Get current user
export const getCurrentUser = async (): Promise<UserDetails> => {
  const token = localStorage.getItem("access_token");

  const response = await axios.get<UserDetails>(
    `${API_URL}/me`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
      withCredentials: true,
    }
  );

  return response.data;
};
