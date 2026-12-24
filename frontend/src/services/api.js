import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:5000/api" });
export const mediaUrl = (path) => path && (path.startsWith("http") ? path : `${api.defaults.baseURL.replace(/\/api$/, "")}${path}`);

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("edumind_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Keep the current page visible when the local API is unavailable or a
    // development token expires. Individual screens can then show a useful
    // empty/error state instead of immediately disappearing back to Landing.
    if (error.response?.status === 401) error.isSessionExpired = true;
    return Promise.reject(error);
  },
);

export async function request(method, url, data, config = {}) {
  try {
    const response = await api.request({ method, url, data, ...config });
    return response.data.data;
  } catch (error) {
    throw new Error(error.response?.data?.error?.message || (error.isSessionExpired ? "Your session has expired. Please sign in again when the API is available." : "The service is unavailable. Please try again."));
  }
}

export async function fetchProtectedMedia(url) {
  try {
    const response = await api.get(url, { responseType: "blob" });
    return URL.createObjectURL(response.data);
  } catch (error) {
    throw new Error(error.response?.data?.error?.message || "The video is unavailable.");
  }
}

export const authApi = {
  login: (payload) => request("post", "/auth/login", payload),
  register: (payload) => request("post", "/auth/register", payload),
  forgotPassword: (payload) => request("post", "/auth/forgot-password", payload),
  resetPassword: (payload) => request("post", "/auth/reset-password", payload),
  me: () => request("get", "/auth/me"),
  updateProfile: (payload) => request("put", "/auth/me", payload),
  changePassword: (payload) => request("put", "/auth/me/password", payload),
  deleteAccount: (payload) => request("delete", "/auth/me", payload),
};

export default api;


