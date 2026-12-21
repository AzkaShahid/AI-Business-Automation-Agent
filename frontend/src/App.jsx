
import { useEffect, useState } from "react";

import {
  LayoutDashboard,
  Inbox,
  Users,
  ShieldCheck,
  CalendarDays,
  Clock3,
  Workflow,
  Zap,
  RefreshCw,
  Mail,
  MessageCircle,
  CheckCircle2,
  AlertCircle,
  Menu,
  X,
  Send,
  ArrowUpRight,
  Bot,
  LoaderCircle,
} from "lucide-react";

import { businessApi } from "./api";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Communications", icon: Inbox },
  { name: "CRM Leads", icon: Users },
  { name: "Approvals", icon: ShieldCheck },
  { name: "Meetings", icon: CalendarDays },
  { name: "Follow-ups", icon: Clock3 },
  { name: "Automation", icon: Workflow },
];

const initialData = {
  leads: [],
  communications: [],
  approvals: [],
  followups: [],
  integrations: {},
};

function asArray(value, key) {
  if (Array.isArray(value)) return value;

  if (Array.isArray(value?.[key])) {
    return value[key];
  }

  if (Array.isArray(value?.data)) {
    return value.data;
  }

  throw new Error(`Unexpected ${key} response`);
}

function formatDate(value) {
  if (!value) return "—";

  const normalized = String(value).replace(" ", "T");

  const date = new Date(
    /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(
      normalized
    )
      ? `${normalized}Z`
      : normalized
  );

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString();
}

function readable(value) {
  return String(value || "unknown")
    .replaceAll("_", " ");
}

function Badge({ value }) {
  const normalized = String(value || "unknown")
    .toLowerCase();

  let tone = "neutral";

  if (
    [
      "completed",
      "processed",
      "low",
      "booked",
      "live",
    ].includes(normalized)
  ) {
    tone = "green";
  }

  if (
    [
      "pending",
      "pending_approval",
      "medium",
      "simulation",
      "simulated",
      "needs_review",
      "executing",
    ].includes(normalized)
  ) {
    tone = "amber";
  }

  if (
    [
      "high",
      "failed",
      "rejected",
      "blocked",
      "critical",
    ].includes(normalized)
  ) {
    tone = "red";
  }

  return (
    <span className={`status-badge ${tone}`}>
      {readable(value)}
    </span>
  );
}

function EmptyState({ text = "No records found." }) {
  return (
    <div className="empty-state">
      <Inbox size={30} />
      <p>{text}</p>
    </div>
  );
}

function Panel({ title, subtitle, children }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>

      {children}
    </section>
  );
}

function StatCard({ title, value, icon: Icon, color }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        <Icon size={21} />
      </div>

      <p>{title}</p>
      <h2>{value}</h2>
    </div>
  );
}

function DataTable({ columns, rows }) {
  if (!rows.length) {
    return <EmptyState />;
  }

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.label}>
                {column.label}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id || row.message_id || index}>
              {columns.map((column) => (
                <td key={column.label}>
                  {column.render
                    ? column.render(row)
                    : row[column.key] ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function App() {
  const [page, setPage] = useState("Overview");
  const [data, setData] = useState(initialData);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [online, setOnline] = useState(false);
  const [notice, setNotice] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [search, setSearch] = useState("");
  const [channel, setChannel] = useState("all");
  const [approvalFilter, setApprovalFilter] =
    useState("pending");

  const [sender, setSender] = useState("");
  const [message, setMessage] = useState("");

  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");

  const [calendarResult, setCalendarResult] =
    useState(null);

  const [automationResult, setAutomationResult] =
    useState(null);

  const [whatsappResult, setWhatsappResult] =
    useState(null);

  async function refresh() {
    setLoading(true);

    const requests = [
      ["leads", businessApi.leads],
      ["communications", businessApi.communications],
      ["approvals", businessApi.approvals],
      ["followups", businessApi.followups],
      ["integrations", businessApi.integrations],
    ];

    const results = await Promise.allSettled(
      requests.map(async ([key, request]) => {
        const response = await request();

        return [
          key,
          key === "integrations"
            ? response.data
            : asArray(response.data, key),
        ];
      })
    );

    const updates = {};
    const failures = [];

    results.forEach((result, index) => {
      if (result.status === "fulfilled") {
        const [key, value] = result.value;
        updates[key] = value;
      } else {
        failures.push(requests[index][0]);
      }
    });

    setData((previous) => ({
      ...previous,
      ...updates,
    }));

    try {
      await businessApi.health();
      setOnline(true);
    } catch {
      setOnline(false);
    }

    if (failures.length) {
      setNotice({
        type: "error",
        text: `Could not refresh: ${failures.join(", ")}. Displayed data may be stale.`,
      });
    }

    setLoading(false);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      refresh();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  async function execute(label, operation, onResult) {
    if (busy) return;

    setBusy(label);
    setNotice(null);

    try {
      const response = await operation();

      if (onResult) {
        onResult(response.data);
      }

      const status = response.data?.status;

      const unsuccessful = [
        "blocked",
        "failed",
        "needs_review",
        "executing",
      ].includes(status);

      setNotice({
        type: unsuccessful ? "error" : "success",
        text: `${label}: ${
          status ? readable(status) : "request completed"
        }`,
      });

      await refresh();
    } catch (error) {
      const detail = error.response?.data?.detail;

      setNotice({
        type: "error",
        text:
          typeof detail === "string"
            ? detail
            : error.message || "Request failed.",
      });
    } finally {
      setBusy("");
    }
  }

  function navigate(name) {
    setPage(name);
    setSearch("");
    setMobileOpen(false);
  }

  function resolve(id, approved) {
    const action = approved ? "approve" : "reject";

    if (
      !window.confirm(
        `Are you sure you want to ${action} this action?`
      )
    ) {
      return;
    }

    execute(
      approved ? "Approval" : "Rejection",
      () => businessApi.resolveApproval(id, approved)
    );
  }

  const pendingApprovals = data.approvals.filter(
    (item) => item.status === "pending"
  );

  const meetingApprovals = data.approvals.filter(
    (item) => item.action_type === "book_meeting"
  );

  const intentCounts = data.communications.reduce(
    (counts, item) => {
      const intent = item.intent || "general";
      counts[intent] = (counts[intent] || 0) + 1;
      return counts;
    },
    {}
  );

  const filteredCommunications =
    data.communications.filter((item) => {
      const matchesChannel =
        channel === "all" || item.channel === channel;

      const matchesSearch = JSON.stringify(item)
        .toLowerCase()
        .includes(search.toLowerCase());

      return matchesChannel && matchesSearch;
    });

  const filteredLeads = data.leads.filter((item) =>
    JSON.stringify(item)
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const filteredApprovals = data.approvals.filter(
    (item) =>
      approvalFilter === "all" ||
      item.status === approvalFilter
  );

  const communicationColumns = [
    {
      label: "Channel",
      render: (row) => (
        <span className="channel-label">
          {row.channel === "gmail" ? (
            <Mail size={15} />
          ) : (
            <MessageCircle size={15} />
          )}
          {row.channel}
        </span>
      ),
    },
    { label: "Sender", key: "sender" },
    {
      label: "Intent",
      render: (row) => readable(row.intent),
    },
    {
      label: "Priority",
      render: (row) => <Badge value={row.priority} />,
    },
    {
      label: "Received",
      render: (row) => formatDate(row.created_at),
    },
  ];

  function renderOverview() {
    return (
      <>
        <div className="stats-grid">
          <StatCard
            title="Communications"
            value={data.communications.length}
            icon={Inbox}
            color="indigo"
          />

          <StatCard
            title="CRM Leads"
            value={data.leads.length}
            icon={Users}
            color="blue"
          />

          <StatCard
            title="Pending Approvals"
            value={pendingApprovals.length}
            icon={ShieldCheck}
            color="orange"
          />

          <StatCard
            title="Follow-ups Due"
            value={data.followups.length}
            icon={Clock3}
            color="green"
          />
        </div>

        <div className="overview-grid">
          <Panel
            title="Message intelligence"
            subtitle="Distribution of detected business intents"
          >
            {Object.keys(intentCounts).length ? (
              <div className="chart">
                {Object.entries(intentCounts)
                  .sort((a, b) => b[1] - a[1])
                  .map(([intent, count]) => (
                    <div className="chart-row" key={intent}>
                      <div className="chart-label">
                        <span>{readable(intent)}</span>
                        <strong>{count}</strong>
                      </div>

                      <div className="chart-track">
                        <div
                          className="chart-fill"
                          style={{
                            width: `${
                              (count /
                                data.communications.length) *
                              100
                            }%`,
                          }}
                        />
                      </div>
                    </div>
                  ))}
              </div>
            ) : (
              <EmptyState text="No communications yet." />
            )}
          </Panel>

          <Panel
            title="Integration configuration"
            subtitle="Configured services and execution modes"
          >
            <div className="integration-list">
              <div>
                <Mail size={19} />
                <span>Gmail</span>
                <Badge
                  value={
                    data.integrations.gmail?.token_present
                      ? "configured"
                      : "not configured"
                  }
                />
              </div>

              <div>
                <CalendarDays size={19} />
                <span>Google Calendar</span>
                <Badge
                  value={
                    data.integrations.calendar?.token_present
                      ? "configured"
                      : "not configured"
                  }
                />
              </div>

              <div>
                <MessageCircle size={19} />
                <span>WhatsApp</span>
                <Badge
                  value={
                    data.integrations.whatsapp?.mode ||
                    "unknown"
                  }
                />
              </div>

              <div>
                <Workflow size={19} />
                <span>n8n</span>
                <Badge
                  value={
                    data.integrations.n8n?.mode || "unknown"
                  }
                />
              </div>

              <div>
                <Bot size={19} />
                <span>AI Model</span>
                <strong>
                  {data.integrations.ai?.model || "Unknown"}
                </strong>
              </div>
            </div>
          </Panel>
        </div>

        <Panel
          title="Recent communications"
          subtitle="Latest recorded business interactions"
        >
          <DataTable
            columns={communicationColumns}
            rows={[...data.communications]
              .sort((a, b) =>
                String(b.created_at).localeCompare(
                  String(a.created_at)
                )
              )
              .slice(0, 5)}
          />

          <button
            className="text-button"
            onClick={() => navigate("Communications")}
          >
            View all communications
            <ArrowUpRight size={15} />
          </button>
        </Panel>
      </>
    );
  }

  function renderCommunications() {
    return (
      <>
        <Panel title="Unified communications">
          <div className="toolbar">
            <input
              placeholder="Search communications..."
              value={search}
              onChange={(event) =>
                setSearch(event.target.value)
              }
            />

            <select
              value={channel}
              onChange={(event) =>
                setChannel(event.target.value)
              }
            >
              <option value="all">All channels</option>
              <option value="gmail">Gmail</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="web">Web</option>
            </select>

            <button
              className="primary-button"
              disabled={!!busy}
              onClick={() =>
                execute(
                  "Gmail processing",
                  businessApi.processGmail,
                  setAutomationResult
                )
              }
            >
              <Mail size={16} />
              Process Gmail
            </button>
          </div>

          <DataTable
            columns={communicationColumns}
            rows={filteredCommunications}
          />
        </Panel>

        <Panel
          title="Test WhatsApp workflow"
          subtitle="Simulate an incoming customer message"
        >
          <div className="info-banner">
            <AlertCircle size={18} />
            WhatsApp mode:{" "}
            {data.integrations.whatsapp?.mode || "unknown"}.
            Simulation does not deliver real messages.
          </div>

          <form
            className="form-stack"
            onSubmit={(event) => {
              event.preventDefault();

              execute(
                "WhatsApp processing",
                () =>
                  businessApi.testWhatsApp(sender, message),
                setWhatsappResult
              );
            }}
          >
            <label>Customer phone number</label>
            <input
              required
              placeholder="+923XXXXXXXXX"
              value={sender}
              onChange={(event) =>
                setSender(event.target.value)
              }
            />

            <label>Customer message</label>
            <textarea
              required
              rows={4}
              value={message}
              onChange={(event) =>
                setMessage(event.target.value)
              }
              placeholder="Hello, I need an AI chatbot for my business..."
            />

            <button
              className="primary-button"
              disabled={!!busy}
            >
              <Send size={16} />
              Process message
            </button>
          </form>

          {whatsappResult && (
            <div className="result-box">
              <h3>AI analysis</h3>

              <p>
                Intent:{" "}
                <strong>
                  {readable(
                    whatsappResult.analysis?.intent
                  )}
                </strong>
              </p>

              <p>
                Confidence:{" "}
                {Math.round(
                  (whatsappResult.analysis?.confidence || 0) *
                    100
                )}
                %
              </p>

              <p>
                {whatsappResult.analysis?.suggested_reply}
              </p>

              {whatsappResult.reply_approval_id && (
                <button
                  className="secondary-button"
                  onClick={() => navigate("Approvals")}
                >
                  Review proposed reply
                </button>
              )}
            </div>
          )}
        </Panel>
      </>
    );
  }

  function renderLeads() {
    return (
      <Panel
        title="Customer relationship management"
        subtitle="Leads automatically extracted by the AI agent"
      >
        <div className="toolbar">
          <input
            placeholder="Search customers or services..."
            value={search}
            onChange={(event) =>
              setSearch(event.target.value)
            }
          />
        </div>

        <DataTable
          rows={filteredLeads}
          columns={[
            { label: "ID", key: "id" },
            {
              label: "Customer",
              render: (row) =>
                row.customer_name || row.company || "Unknown",
            },
            {
              label: "Contact",
              render: (row) =>
                row.email || row.phone || "—",
            },
            {
              label: "Requested service",
              key: "requested_service",
            },
            { label: "Budget", key: "budget" },
            {
              label: "Status",
              render: (row) => <Badge value={row.status} />,
            },
          ]}
        />
      </Panel>
    );
  }

  function renderApprovalCard(item) {
    return (
      <div className="approval-card" key={item.id}>
        <div className="approval-header">
          <div>
            <h3>{readable(item.action_type)}</h3>
            <p>{formatDate(item.created_at)}</p>
          </div>

          <Badge value={item.status} />
        </div>

        <div className="payload">
          {Object.entries(item.payload || {}).map(
            ([key, value]) => (
              <div key={key}>
                <strong>{readable(key)}</strong>
                <p>
                  {typeof value === "object"
                    ? JSON.stringify(value)
                    : String(value ?? "—")}
                </p>
              </div>
            )
          )}
        </div>

        {item.result && (
          <div className="result-box">
            <strong>Execution result</strong>

            <div className="result-status">
              <Badge value={item.result.status} />
            </div>

            {item.result.status === "simulated" && (
              <p>
                Simulation completed. No real message sent.
              </p>
            )}

            {item.result.status === "sent" && (
              <p>
                API accepted the message. Delivery is not
                independently confirmed.
              </p>
            )}

            {item.result.event_link && (
              <a
                href={item.result.event_link}
                target="_blank"
                rel="noreferrer"
              >
                Open calendar event
              </a>
            )}

            {item.result.error_type && (
              <p>{item.result.error_type}</p>
            )}
          </div>
        )}

        {item.status === "pending" && (
          <div className="approval-actions">
            <button
              className="approve-button"
              disabled={!!busy}
              onClick={() => resolve(item.id, true)}
            >
              <CheckCircle2 size={16} />
              Approve
            </button>

            <button
              className="reject-button"
              disabled={!!busy}
              onClick={() => resolve(item.id, false)}
            >
              <X size={16} />
              Reject
            </button>
          </div>
        )}
      </div>
    );
  }

  function renderApprovals() {
    return (
      <Panel
        title="Human approval center"
        subtitle="Review AI-proposed actions before execution"
      >
        <div className="toolbar">
          <select
            value={approvalFilter}
            onChange={(event) =>
              setApprovalFilter(event.target.value)
            }
          >
            <option value="pending">Pending</option>
            <option value="all">All approvals</option>
            <option value="completed">Completed</option>
            <option value="rejected">Rejected</option>
            <option value="needs_review">Needs review</option>
            <option value="blocked">Blocked</option>
            <option value="executing">Executing</option>
          </select>
        </div>

        <div className="approval-grid">
          {filteredApprovals.map(renderApprovalCard)}
        </div>

        {!filteredApprovals.length && (
          <EmptyState text="No matching approvals." />
        )}
      </Panel>
    );
  }

  function renderMeetings() {
    return (
      <>
        <Panel
          title="Calendar availability"
          subtitle="Check available time slots before scheduling"
        >
          <form
            className="form-stack"
            onSubmit={(event) => {
              event.preventDefault();

              if (
                new Date(end).getTime() <=
                new Date(start).getTime()
              ) {
                setNotice({
                  type: "error",
                  text: "End time must be after start time.",
                });

                return;
              }

              execute(
                "Calendar availability",
                () =>
                  businessApi.checkCalendar(
                    new Date(start).toISOString(),
                    new Date(end).toISOString()
                  ),
                setCalendarResult
              );
            }}
          >
            <label>Start date and time (local time)</label>
            <input
              type="datetime-local"
              required
              value={start}
              onChange={(event) =>
                setStart(event.target.value)
              }
            />

            <label>End date and time (local time)</label>
            <input
              type="datetime-local"
              required
              value={end}
              onChange={(event) =>
                setEnd(event.target.value)
              }
            />

            <button
              className="primary-button"
              disabled={!!busy}
            >
              <CalendarDays size={16} />
              Check availability
            </button>
          </form>

          {calendarResult && (
            <div className="result-box">
              <Badge
                value={
                  calendarResult.available
                    ? "available"
                    : "blocked"
                }
              />

              <p>
                {calendarResult.available
                  ? "This time slot is currently available."
                  : "This time slot has a calendar conflict."}
              </p>
            </div>
          )}
        </Panel>

        <Panel
          title="Meeting requests"
          subtitle="AI-extracted meeting details and booking approvals"
        >
          <div className="approval-grid">
            {meetingApprovals.map(renderApprovalCard)}
          </div>

          {!meetingApprovals.length && (
            <EmptyState text="No meeting requests yet." />
          )}
        </Panel>
      </>
    );
  }

  function renderFollowups() {
    return (
      <Panel
        title="Customer follow-ups"
        subtitle="New leads without recorded incoming contact for at least three days"
      >
        {data.followups.length ? (
          <div className="approval-grid">
            {data.followups.map((item, index) => (
              <div
                className="approval-card"
                key={item.id || item.lead_id || index}
              >
                <h3>
                  {item.customer_name ||
                    item.company ||
                    "Customer"}
                </h3>

                <p>{item.email || item.phone || "—"}</p>

                <p>
                  Last contact:{" "}
                  {formatDate(item.last_contact)}
                </p>

                <div className="result-box">
                  <Badge value="follow_up_suggested" />

                  <p>
                    {item.suggested_reply ||
                      item.suggested_message ||
                      item.message ||
                      item.follow_up_message ||
                      "Review this lead for a follow-up."}
                  </p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState text="No follow-ups currently due." />
        )}

        <div className="info-banner">
          <AlertCircle size={18} />
          Follow-ups are suggestions. Messages are not sent
          automatically.
        </div>
      </Panel>
    );
  }

  function renderAutomation() {
    return (
      <>
        <Panel
          title="Business automation engine"
          subtitle="Execute and monitor automated workflows"
        >
          <div className="automation-card">
            <div className="stat-icon indigo">
              <Workflow size={24} />
            </div>

            <div>
              <h3>Scheduled business processing</h3>

              <p>
                Process Gmail messages, update CRM records,
                prepare approvals and identify due follow-ups.
              </p>

              <small>
                Scheduled through your local n8n workflow.
              </small>
            </div>

            <button
              className="primary-button"
              disabled={!!busy}
              onClick={() =>
                execute(
                  "Business automation",
                  businessApi.runAutomation,
                  setAutomationResult
                )
              }
            >
              <Zap size={16} />
              Run now
            </button>
          </div>
        </Panel>

        <Panel
          title="Latest manual execution"
          subtitle="Result from the most recent dashboard-triggered workflow"
        >
          {automationResult ? (
            <pre className="json-result">
              {JSON.stringify(automationResult, null, 2)}
            </pre>
          ) : (
            <EmptyState text="Run a workflow to see its results." />
          )}
        </Panel>

        <Panel title="n8n orchestration">
          <div className="workflow-diagram">
            {[
              "Schedule Trigger",
              "FastAPI Agent",
              "Gmail + CRM",
              "Follow-up Check",
            ].map((step, index) => (
              <div className="workflow-step" key={step}>
                <span>{index + 1}</span>
                {step}
              </div>
            ))}
          </div>

          <a
            className="text-button"
            href="http://localhost:5678"
            target="_blank"
            rel="noreferrer"
          >
            Open n8n workspace
            <ArrowUpRight size={15} />
          </a>
        </Panel>
      </>
    );
  }

  const pages = {
    Overview: renderOverview,
    Communications: renderCommunications,
    "CRM Leads": renderLeads,
    Approvals: renderApprovals,
    Meetings: renderMeetings,
    "Follow-ups": renderFollowups,
    Automation: renderAutomation,
  };

  return (
    <div className="app-shell">
      {mobileOpen && (
        <div
          className="mobile-overlay"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${mobileOpen ? "open" : ""}`}
      >
        <div className="brand">
          <div className="brand-icon">
            <Zap size={23} />
          </div>

          <div>
            <h2>Business AI</h2>
            <p>Automation workspace</p>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${
                page === name ? "active" : ""
              }`}
              onClick={() => navigate(name)}
            >
              <Icon size={19} />
              <span>{name}</span>

              {name === "Approvals" &&
                pendingApprovals.length > 0 && (
                  <span className="nav-count">
                    {pendingApprovals.length}
                  </span>
                )}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <Bot size={20} />

          <div>
            <strong>Local AI Engine</strong>
            <p>
              {data.integrations.ai?.model || "Ollama"}
            </p>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-menu"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={23} />
            </button>

            Workspace / {page}
          </div>

          <div className="header-actions">
            <span className="connection-status">
              <span
                className={`connection-dot ${
                  online ? "online" : "offline"
                }`}
              />

              {online ? "API online" : "API offline"}
            </span>

            <button
              className="icon-button"
              onClick={refresh}
              disabled={loading || !!busy}
              aria-label="Refresh dashboard"
            >
              <RefreshCw
                size={18}
                className={loading ? "spin" : ""}
              />
            </button>
          </div>
        </header>

        <div className="main-content">
          <div className="page-heading">
            <div>
              <h1>
                {page === "Overview"
                  ? "Business Overview"
                  : page}
              </h1>

              <p>
                Manage your AI-powered business operations.
              </p>
            </div>

            <button
              className="primary-button"
              disabled={!!busy}
              onClick={() =>
                execute(
                  "Business automation",
                  businessApi.runAutomation,
                  setAutomationResult
                )
              }
            >
              {busy ? (
                <LoaderCircle size={17} className="spin" />
              ) : (
                <Zap size={17} />
              )}

              {busy || "Run automation"}
            </button>
          </div>

          {notice && (
            <div
              className={`notification ${notice.type}`}
              role="status"
            >
              {notice.type === "error" ? (
                <AlertCircle size={19} />
              ) : (
                <CheckCircle2 size={19} />
              )}

              <span>{notice.text}</span>

              <button
                onClick={() => setNotice(null)}
                aria-label="Dismiss notification"
              >
                <X size={17} />
              </button>
            </div>
          )}

          {loading && (
            <div className="loading-text">
              <LoaderCircle size={16} className="spin" />
              Refreshing business data...
            </div>
          )}

          {pages[page]()}
        </div>
      </main>
    </div>
  );
}

export default App;
