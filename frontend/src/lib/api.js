import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8811";

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

// Attach the admin JWT automatically if one is stored (set after login)
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("apix_admin_token");
  if (token && config.url?.includes("/api/admin")) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const endpoints = {
  latest: () => api.get("/api/index/latest"),
  timeseries: (days = 45) => api.get(`/api/index/timeseries?days=${days}`),
  routes: () => api.get("/api/routes"),
  heatmap: () => api.get("/api/routes/heatmap"),
  elasticity: (code) => api.get(`/api/routes/${code}/elasticity`),
  history: (code, ap = 15, days = 45) =>
    api.get(`/api/routes/${code}/history?ap=${ap}&days=${days}`),
  quotesSummary: () => api.get("/api/quotes/summary"),
  dgcaBacktest: () => api.get("/api/validation/dgca-backtest"),
  cpiComparison: () => api.get("/api/validation/cpi-comparison"),
  bestTimeToBook: (code) => api.get(`/api/routes/${code}/best-time-to-book`),
  activeAlerts: () => api.get("/api/alerts/active"),
  cpiSimulation: (sharePct = 8) =>
    api.get(`/api/simulation/cpi-contribution?air_travel_share_pct=${sharePct}`),
  login: (username, password) => {
    const form = new URLSearchParams();
    form.append("username", username);
    form.append("password", password);
    return api.post("/api/auth/login", form, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
  },
  me: () => api.get("/api/auth/me"),
  triggerCollection: () => api.post("/api/admin/run-collection"),
  createApiKey: (organization, contact_email) =>
    api.post("/api/admin/api-keys", { organization, contact_email }),
};

export default api;
