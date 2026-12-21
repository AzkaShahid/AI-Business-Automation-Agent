
import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000",
  timeout: 600000,
});

export const businessApi = {
  health: () => api.get("/health"),

  leads: () => api.get("/api/crm/leads"),

  communications: () =>
    api.get("/api/communications"),

  approvals: () =>
    api.get("/api/approvals"),

  followups: () =>
    api.get("/api/followups?days=3"),

  integrations: () =>
    api.get("/api/integrations/status"),

  processGmail: () =>
    api.post("/api/gmail/process?limit=5"),

  runAutomation: () =>
    api.post("/api/automation/run"),

  resolveApproval: (id, approved) =>
    api.post(`/api/approvals/${id}/resolve`, {
      approved,
    }),

  checkCalendar: (start, end) =>
    api.post("/api/calendar/availability", {
      start,
      end,
    }),

  testWhatsApp: (sender, content) =>
    api.post("/api/whatsapp/test", {
      message_id: `WA-${crypto.randomUUID()}`,
      channel: "whatsapp",
      sender,
      content,
    }),
};

export default api;
