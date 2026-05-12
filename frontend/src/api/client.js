import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 10000,
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry && originalRequest.url !== "/token/") {
      if (isRefreshing) {
        try {
          const token = await new Promise((resolve, reject) => {
            failedQueue.push({ resolve, reject });
          });
          originalRequest.headers.Authorization = `Bearer ${token}`;
          return api(originalRequest);
        } catch (err) {
          return Promise.reject(err);
        }
      }

      originalRequest._retry = true;
      isRefreshing = true;
      const refreshToken = sessionStorage.getItem("refresh_token");

      if (refreshToken) {
        try {
          const { data } = await axios.post("/api/token/refresh/", { refresh: refreshToken });
          sessionStorage.setItem("access_token", data.access);
          if (data.refresh) sessionStorage.setItem("refresh_token", data.refresh);
          
          api.defaults.headers.common.Authorization = `Bearer ${data.access}`;
          originalRequest.headers.Authorization = `Bearer ${data.access}`;
          processQueue(null, data.access);
          return api(originalRequest);
        } catch (refreshError) {
          processQueue(refreshError, null);
          sessionStorage.removeItem("access_token");
          sessionStorage.removeItem("refresh_token");
          window.location.reload(); // Force app to clear user state
        } finally {
          isRefreshing = false;
        }
      } else {
        sessionStorage.removeItem("access_token");
        error.userMessage = "Your session has expired. Please log in again.";
        isRefreshing = false;
      }
    } else if (!error.response) {
    } else if (error.response.status === 403) {
      error.userMessage = "You don't have permission to do that.";
    } else if (error.response.status === 404) {
      error.userMessage = "Resource not found.";
    } else if (error.response.status === 429) {
      error.userMessage = "Too many requests. Please slow down.";
    } else if (error.response.status >= 500) {
      error.userMessage = "Server error. Please try again in a moment.";
    } else {
      error.userMessage =
        error.response.data?.detail || "Something went wrong. Please try again.";
    }
    return Promise.reject(error);
  }
);

export default api;
