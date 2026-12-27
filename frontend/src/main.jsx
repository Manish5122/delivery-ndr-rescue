import React, {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { createRoot } from "react-dom/client";

import {
  Activity,
  AlertCircle,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  Headphones,
  Languages,
  LayoutDashboard,
  LifeBuoy,
  MapPin,
  MessageCircle,
  Package,
  RefreshCw,
  Search,
  ShieldCheck,
  Truck,
  UserRound,
  Users,
  X,
  Zap,
} from "lucide-react";

import "./style.css";

const API = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/$/, "");

const NAV_ITEMS = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "NDR shipments", icon: Package },
  { name: "Conversations", icon: MessageCircle },
  { name: "Safety & audit", icon: ShieldCheck },
];

const STATUS_CLASS = {
  open: "warning",
  active: "info",
  resolved: "success",
  closed: "neutral",
  opted_out: "neutral",
  human_takeover: "purple",
  pending: "warning",
};

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function StatusBadge({ status }) {
  const normalized = String(status || "unknown").toLowerCase();

  return (
    <span
      className={`status-badge ${
        STATUS_CLASS[normalized] || "neutral"
      }`}
    >
      <span className="status-dot" />
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Overview");

  const [rows, setRows] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [metrics, setMetrics] = useState({});

  const [query, setQuery] = useState("");

  const [selectedShipment, setSelectedShipment] = useState(null);
  const [selectedConversation, setSelectedConversation] =
    useState(null);

  const [loading, setLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [takeoverLoading, setTakeoverLoading] = useState(false);

  const [error, setError] = useState("");
  const [conversationError, setConversationError] = useState("");

  const [lastUpdated, setLastUpdated] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [
        shipmentResponse,
        metricsResponse,
        conversationResponse,
      ] = await Promise.all([
        fetch(`${API}/api/ops/shipments`),
        fetch(`${API}/api/ops/metrics`),
        fetch(`${API}/api/ops/conversations`),
      ]);

      if (
        !shipmentResponse.ok ||
        !metricsResponse.ok ||
        !conversationResponse.ok
      ) {
        throw new Error(
          "Unable to load dashboard data. Check the backend."
        );
      }

      const [
        shipmentData,
        metricsData,
        conversationData,
      ] = await Promise.all([
        shipmentResponse.json(),
        metricsResponse.json(),
        conversationResponse.json(),
      ]);

      setRows(shipmentData.items || []);
      setMetrics(metricsData);
      setConversations(conversationData.items || []);

      setLastUpdated(new Date());
    } catch (err) {
      console.error("Dashboard loading error:", err);
      setError(
        err.message || "Backend connection failed."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();

    const timer = setInterval(load, 12000);

    return () => clearInterval(timer);
  }, [load]);

  const filteredRows = useMemo(() => {
    const term = query.trim().toLowerCase();

    if (!term) return rows;

    return rows.filter((row) =>
      `${row.awb || ""} ${row.brand || ""} ${
        row.reason || ""
      } ${row.city || ""}`
        .toLowerCase()
        .includes(term)
    );
  }, [rows, query]);

  const filteredConversations = useMemo(() => {
    const term = query.trim().toLowerCase();

    if (!term) return conversations;

    return conversations.filter((item) =>
      `${item.awb || ""} ${item.status || ""} ${
        item.language || ""
      } ${item.last_message || ""}`
        .toLowerCase()
        .includes(term)
    );
  }, [conversations, query]);

  function navigate(page) {
    setActivePage(page);
    setQuery("");
    setSelectedShipment(null);
    setSelectedConversation(null);
    setConversationError("");
  }

  function openShipment(row) {
    setSelectedShipment(row);
    setSelectedConversation(null);
  }

  async function openConversation(conversationId) {
    setDetailLoading(true);
    setConversationError("");
    setSelectedShipment(null);
    setSelectedConversation(null);

    try {
      const response = await fetch(
        `${API}/api/ops/conversations/${conversationId}`
      );

      if (!response.ok) {
        throw new Error(
          "Unable to retrieve conversation details."
        );
      }

      const data = await response.json();

      setSelectedConversation(data);
    } catch (err) {
      console.error(err);

      setConversationError(
        err.message || "Conversation loading failed."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  function viewShipmentConversations(awb) {
    setSelectedShipment(null);
    setSelectedConversation(null);
    setConversationError("");

    setActivePage("Conversations");
    setQuery(awb || "");
  }

  async function handleTakeover() {
    if (!selectedConversation?.conversation_id) return;

    const confirmed = window.confirm(
      "Transfer this conversation to a human operator?"
    );

    if (!confirmed) return;

    setTakeoverLoading(true);
    setConversationError("");

    try {
      const response = await fetch(
        `${API}/api/ops/conversations/${selectedConversation.conversation_id}/takeover`,
        {
          method: "POST",
        }
      );

      if (!response.ok) {
        throw new Error("Human takeover failed.");
      }

      const conversationId =
        selectedConversation.conversation_id;

      await load();

      await openConversation(conversationId);

    } catch (err) {
      console.error(err);

      setConversationError(
        err.message || "Unable to transfer conversation."
      );
    } finally {
      setTakeoverLoading(false);
    }
  }

  function renderSidebar() {
    return (
      <aside className="sidebar">

        <div className="brand">
          <div className="brand-logo">D</div>

          <div>
            <div className="brand-name">
              Dellivery
            </div>

            <div className="brand-subtitle">
              RESCUE PLATFORM
            </div>
          </div>
        </div>

        <div className="sidebar-label">
          WORKSPACE
        </div>

        <nav className="navigation">
          {NAV_ITEMS.map(({ name, icon: Icon }) => (
            <button
              key={name}
              type="button"
              className={`nav-link ${
                activePage === name ? "active" : ""
              }`}
              onClick={() => navigate(name)}
            >
              <Icon size={19} />

              <span>{name}</span>

              {name === "Conversations" &&
                conversations.length > 0 && (
                  <span className="nav-count">
                    {conversations.length}
                  </span>
                )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">

          <div className="support-card">
            <div className="support-icon">
              <LifeBuoy size={20} />
            </div>

            <div>
              <strong>Need assistance?</strong>
              <small>Operations workspace</small>
            </div>
          </div>

          <div className="sidebar-footer">
            <div className="online-indicator" />
            NDR RESCUE PILOT
            <small>Version 1.0</small>
          </div>

        </div>
      </aside>
    );
  }

  function renderHeader() {
    const descriptions = {
      Overview:
        "Your delivery recovery operations at a glance.",
      "NDR shipments":
        "Monitor failed deliveries and manage recovery.",
      Conversations:
        "Manage customer interactions and recovery journeys.",
      "Safety & audit":
        "Customer protection, compliance and audit monitoring.",
    };

    return (
      <header className="top-header">

        <div>
          <div className="breadcrumb">
            OPERATIONS <span>/</span> INDIA
          </div>

          <h1>
            {activePage === "Overview"
              ? "Rescue command center"
              : activePage}
          </h1>

          <p>{descriptions[activePage]}</p>
        </div>

        <div className="header-actions">

          <div className="live-indicator">
            <span />
            Live monitoring
          </div>

          <button
            type="button"
            className="refresh-button"
            onClick={load}
            disabled={loading}
          >
            <RefreshCw
              size={16}
              className={loading ? "spin" : ""}
            />

            {loading ? "Refreshing" : "Refresh"}
          </button>

        </div>
      </header>
    );
  }

  function renderHero() {
    return (
      <section className="hero">

        <div className="hero-content">
          <div className="hero-label">
            <Zap size={14} />
            DELIVERY RECOVERY INTELLIGENCE
          </div>

          <h2>
            Every failed delivery
            <br />
            deserves a second chance.
          </h2>

          <p>
            Rescue failed deliveries, automate customer
            communication and improve delivery success.
          </p>

          <button
            type="button"
            className="hero-button"
            onClick={() => navigate("NDR shipments")}
          >
            Explore shipments
            <ArrowRight size={16} />
          </button>
        </div>

        <div className="hero-decoration">
          <div className="hero-circle circle-one" />
          <div className="hero-circle circle-two" />

          <div className="hero-illustration">
            <Truck size={75} strokeWidth={1.2} />
            <div className="hero-check">
              <CheckCircle2 size={28} />
            </div>
          </div>
        </div>

      </section>
    );
  }

  function renderStats() {
    const cards = [
      {
        label: "Total NDR events",
        value: metrics.total_ndr ?? "—",
        icon: Package,
        color: "blue",
        caption: "Failed delivery records",
      },
      {
        label: "Customers contacted",
        value: metrics.contacted ?? "—",
        icon: Users,
        color: "purple",
        caption: "Communication initiated",
      },
      {
        label: "Successfully rescued",
        value: metrics.resolved ?? "—",
        icon: CheckCircle2,
        color: "green",
        caption: "Recovery actions completed",
      },
      {
        label: "Rescue rate",
        value:
          metrics.rescued_percent !== undefined
            ? `${metrics.rescued_percent}%`
            : "—",
        icon: Activity,
        color: "orange",
        caption: "Share of total NDR events",
      },
    ];

    return (
      <section className="stats-grid">

        {cards.map((card) => {
          const Icon = card.icon;

          return (
            <article className="stat-card" key={card.label}>

              <div className="stat-top">
                <div className={`stat-icon ${card.color}`}>
                  <Icon size={21} />
                </div>

                <span className="stat-indicator">
                  <ArrowUpRight size={15} />
                </span>
              </div>

              <div className="stat-label">
                {card.label}
              </div>

              <div className="stat-value">
                {card.value}
              </div>

              <div className="stat-caption">
                {card.caption}
              </div>

            </article>
          );
        })}

      </section>
    );
  }

  function renderShipmentTable() {
    return (
      <section className="panel">

        <div className="panel-header">
          <div>
            <div className="section-kicker">
              DELIVERY MANAGEMENT
            </div>

            <h2>Shipment queue</h2>

            <p>
              Recent non-delivery reports and recovery status.
            </p>
          </div>

          <div className="search-box">
            <Search size={17} />

            <input
              value={query}
              onChange={(event) =>
                setQuery(event.target.value)
              }
              placeholder="Search AWB, brand or city"
            />

            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                aria-label="Clear search"
              >
                <X size={15} />
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="alert error">
            <AlertCircle size={18} />
            {error}
          </div>
        )}

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>SHIPMENT / BRAND</th>
                <th>FAILURE REASON</th>
                <th>LOCATION</th>
                <th>STATUS</th>
                <th />
              </tr>
            </thead>

            <tbody>
              {filteredRows.slice(0, 100).map((row) => (
                <tr
                  key={row.awb}
                  className="table-row"
                  onClick={() => openShipment(row)}
                >
                  <td>
                    <div className="primary-cell">
                      <div className="table-icon shipment">
                        <Package size={17} />
                      </div>

                      <div>
                        <strong>{row.awb}</strong>
                        <small>{row.brand || "Unknown brand"}</small>
                      </div>
                    </div>
                  </td>

                  <td>
                    <span className="reason-text">
                      {(row.reason || "UNKNOWN").replaceAll(
                        "_",
                        " "
                      )}
                    </span>
                  </td>

                  <td>
                    <div className="location-cell">
                      <MapPin size={14} />
                      {row.city || "—"}
                    </div>
                  </td>

                  <td>
                    <StatusBadge status={row.status} />
                  </td>

                  <td>
                    <ArrowUpRight
                      size={17}
                      className="row-arrow"
                    />
                  </td>
                </tr>
              ))}

              {filteredRows.length === 0 && (
                <tr>
                  <td colSpan="5">
                    <div className="empty-state">
                      <Package size={30} />
                      <strong>No shipments found</strong>
                      <span>
                        Try changing your search.
                      </span>
                    </div>
                  </td>
                </tr>
              )}

            </tbody>
          </table>
        </div>

        <div className="table-footer">
          <span>
            Showing {Math.min(filteredRows.length, 100)} of{" "}
            {filteredRows.length} shipments
          </span>
        </div>

      </section>
    );
  }

  function renderRecentConversations() {
    return (
      <section className="panel">

        <div className="panel-header">
          <div>
            <div className="section-kicker">
              CUSTOMER ENGAGEMENT
            </div>

            <h2>Recent conversations</h2>

            <p>
              Latest interactions with customers.
            </p>
          </div>

          <button
            className="text-button"
            type="button"
            onClick={() => navigate("Conversations")}
          >
            View all
            <ArrowRight size={15} />
          </button>
        </div>

        {conversations.slice(0, 5).map((item) => (
          <button
            type="button"
            className="recent-conversation"
            key={item.conversation_id}
            onClick={() =>
              openConversation(item.conversation_id)
            }
          >
            <div className="conversation-avatar">
              <MessageCircle size={19} />
            </div>

            <div className="conversation-main">
              <strong>{item.awb}</strong>
              <span>
                {item.last_message || "No message"}
              </span>
            </div>

            <div className="conversation-right">
              <StatusBadge status={item.status} />
              <small>{item.message_count} messages</small>
            </div>
          </button>
        ))}

        {conversations.length === 0 && (
          <div className="empty-state">
            <MessageCircle size={30} />
            <strong>No conversations yet</strong>
            <span>Customer interactions will appear here.</span>
          </div>
        )}

      </section>
    );
  }

  function renderOverview() {
    return (
      <>
        {renderHero()}
        {renderStats()}

        <div className="content-grid">
          <div className="content-main">
            {renderShipmentTable()}
          </div>

          <div className="content-side">
            {renderRecentConversations()}

            <div className="insight-card">
              <div className="insight-icon">
                <ShieldCheck size={23} />
              </div>

              <div>
                <strong>Safety first</strong>
                <p>
                  Customer consent, opt-out handling and
                  PII protection are important parts of
                  every recovery journey.
                </p>

                <button
                  type="button"
                  onClick={() => navigate("Safety & audit")}
                >
                  View safeguards
                  <ArrowRight size={14} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </>
    );
  }

  function renderShipments() {
    return (
      <>
        {renderStats()}
        {renderShipmentTable()}
      </>
    );
  }

  function renderConversations() {
    return (
      <section className="panel">

        <div className="panel-header">
          <div>
            <div className="section-kicker">
              CUSTOMER ENGAGEMENT
            </div>

            <h2>Conversation center</h2>

            <p>
              Track conversations and manage customer recovery.
            </p>
          </div>

          <div className="search-box">
            <Search size={17} />

            <input
              value={query}
              onChange={(event) =>
                setQuery(event.target.value)
              }
              placeholder="Search AWB or message"
            />

            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                aria-label="Clear search"
              >
                <X size={15} />
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="alert error">
            <AlertCircle size={18} />
            {error}
          </div>
        )}

        {conversationError && (
          <div className="alert error">
            <AlertCircle size={18} />
            {conversationError}
          </div>
        )}

        <div className="conversation-summary">
          <div>
            <MessageCircle size={19} />
            <span>
              {filteredConversations.length} conversations
            </span>
          </div>

          <span>
            Automatically refreshed every 12 seconds
          </span>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>SHIPMENT</th>
                <th>LATEST MESSAGE</th>
                <th>LANGUAGE</th>
                <th>MESSAGES</th>
                <th>STATUS</th>
                <th />
              </tr>
            </thead>

            <tbody>
              {filteredConversations.map((item) => (
                <tr
                  key={item.conversation_id}
                  className="table-row"
                  onClick={() =>
                    openConversation(item.conversation_id)
                  }
                >
                  <td>
                    <div className="primary-cell">
                      <div className="table-icon conversation">
                        <MessageCircle size={17} />
                      </div>

                      <div>
                        <strong>{item.awb}</strong>
                        <small>
                          {formatDate(item.created_at)}
                        </small>
                      </div>
                    </div>
                  </td>

                  <td>
                    <span className="message-preview">
                      {item.last_message || "No messages"}
                    </span>
                  </td>

                  <td>
                    <span className="language-tag">
                      {(item.language || "unknown").toUpperCase()}
                    </span>
                  </td>

                  <td>
                    <span className="message-count">
                      {item.message_count ?? 0}
                    </span>
                  </td>

                  <td>
                    <StatusBadge status={item.status} />
                  </td>

                  <td>
                    <ArrowUpRight
                      size={17}
                      className="row-arrow"
                    />
                  </td>
                </tr>
              ))}

              {filteredConversations.length === 0 && (
                <tr>
                  <td colSpan="6">
                    <div className="empty-state">
                      <MessageCircle size={32} />

                      <strong>No conversations found</strong>

                      <span>
                        Create a customer conversation or
                        change the search.
                      </span>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

      </section>
    );
  }

  function renderSafety() {
    const safeguards = [
      {
        icon: ShieldCheck,
        title: "Customer opt-out",
        text:
          "STOP requests are respected and further automated messaging is blocked.",
        status: "Tested",
        color: "green",
      },
      {
        icon: CheckCircle2,
        title: "Explicit confirmation",
        text:
          "Customer confirmation is required before supported delivery actions.",
        status: "Tested",
        color: "blue",
      },
      {
        icon: AlertCircle,
        title: "Abuse handling",
        text:
          "Abusive conversations are handled politely and closed.",
        status: "Tested",
        color: "orange",
      },
      {
        icon: ShieldCheck,
        title: "PII protection",
        text:
          "Personal information is masked in the operations console.",
        status: "Implemented",
        color: "purple",
      },
    ];

    return (
      <>
        <section className="safety-hero">
          <div className="safety-hero-icon">
            <ShieldCheck size={37} />
          </div>

          <div>
            <h2>Trust is part of every delivery.</h2>
            <p>
              Customer safety, privacy and consent are
              central to the rescue workflow.
            </p>
          </div>
        </section>

        <section className="safety-grid">
          {safeguards.map((item) => {
            const Icon = item.icon;

            return (
              <article className="safety-card" key={item.title}>
                <div className={`safety-icon ${item.color}`}>
                  <Icon size={23} />
                </div>

                <h3>{item.title}</h3>

                <p>{item.text}</p>

                <StatusBadge status="resolved" />

                <small className="safety-label">
                  {item.status}
                </small>
              </article>
            );
          })}
        </section>

        <div className="safety-note">
          <AlertCircle size={19} />

          <div>
            <strong>Implementation note</strong>
            <p>
              These indicators reflect the current project
              implementation and previously tested safeguards.
              They are not a substitute for a complete
              production security audit.
            </p>
          </div>
        </div>
      </>
    );
  }

  function renderCurrentPage() {
    switch (activePage) {
      case "Overview":
        return renderOverview();

      case "NDR shipments":
        return renderShipments();

      case "Conversations":
        return renderConversations();

      case "Safety & audit":
        return renderSafety();

      default:
        return renderOverview();
    }
  }

  function renderShipmentDrawer() {
    if (!selectedShipment) return null;

    return (
      <div
        className="drawer-overlay"
        onClick={() => setSelectedShipment(null)}
      >
        <div
          className="drawer"
          onClick={(event) => event.stopPropagation()}
        >
          <button
            className="drawer-close"
            type="button"
            onClick={() => setSelectedShipment(null)}
            aria-label="Close shipment details"
          >
            <X size={20} />
          </button>

          <div className="drawer-heading">
            <div className="section-kicker">
              SHIPMENT DETAILS
            </div>

            <div className="drawer-icon shipment">
              <Package size={24} />
            </div>

            <h2>{selectedShipment.awb}</h2>

            <p>
              {selectedShipment.brand || "Unknown brand"}
              {" · "}
              {selectedShipment.city || "Unknown location"}
            </p>

            <StatusBadge status={selectedShipment.status} />
          </div>

          <div className="drawer-section">
            <h3>Shipment information</h3>

            <div className="detail-row">
              <span>Failure reason</span>
              <strong>
                {(selectedShipment.reason || "UNKNOWN").replaceAll(
                  "_",
                  " "
                )}
              </strong>
            </div>

            <div className="detail-row">
              <span>City</span>
              <strong>{selectedShipment.city || "—"}</strong>
            </div>

            <div className="detail-row">
              <span>Brand</span>
              <strong>{selectedShipment.brand || "—"}</strong>
            </div>
          </div>

          <div className="drawer-section">
            <h3>Shipment timeline</h3>

            {(selectedShipment.timeline || []).length > 0 ? (
              selectedShipment.timeline.map((event, index) => (
                <div className="timeline-event" key={index}>
                  <div className="timeline-dot" />

                  <div>
                    <strong>{event.type}</strong>
                    <p>{event.detail}</p>
                    <small>{formatDate(event.at)}</small>
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state compact">
                <Clock3 size={24} />
                <span>No timeline events recorded.</span>
              </div>
            )}
          </div>

          <button
            className="primary-button full-width"
            type="button"
            onClick={() =>
              viewShipmentConversations(selectedShipment.awb)
            }
          >
            <MessageCircle size={17} />
            View conversations
            <ArrowRight size={16} />
          </button>

        </div>
      </div>
    );
  }

  function renderConversationDrawer() {
    if (!selectedConversation) return null;

    const messages = selectedConversation.messages || [];
    const timeline = selectedConversation.timeline || [];

    return (
      <div
        className="drawer-overlay"
        onClick={() => setSelectedConversation(null)}
      >
        <div
          className="drawer conversation-drawer"
          onClick={(event) => event.stopPropagation()}
        >
          <button
            className="drawer-close"
            type="button"
            onClick={() => setSelectedConversation(null)}
            aria-label="Close conversation"
          >
            <X size={20} />
          </button>

          <div className="drawer-heading">
            <div className="section-kicker">
              CUSTOMER CONVERSATION
            </div>

            <div className="drawer-icon conversation">
              <MessageCircle size={24} />
            </div>

            <h2>{selectedConversation.awb}</h2>

            <div className="conversation-meta">
              <span>
                <Languages size={15} />
                {selectedConversation.language || "Unknown"}
              </span>

              <StatusBadge
                status={selectedConversation.status}
              />
            </div>
          </div>

          <div className="drawer-section">
            <h3>Conversation history</h3>

            <div className="chat-history">
              {messages.length > 0 ? (
                messages.map((message, index) => {
                  const isAssistant =
                    message.role === "assistant";

                  return (
                    <div
                      key={index}
                      className={`chat-message ${
                        isAssistant ? "assistant" : "customer"
                      }`}
                    >
                      <div className="chat-author">
                        {isAssistant
                          ? "Rescue Assistant"
                          : "Customer"}
                      </div>

                      <div className="chat-bubble">
                        {message.text}
                      </div>
                    </div>
                  );
                })
              ) : (
                <div className="empty-state compact">
                  <MessageCircle size={25} />
                  <span>No messages available.</span>
                </div>
              )}
            </div>
          </div>

          <div className="drawer-section">
            <h3>Shipment activity</h3>

            {timeline.length > 0 ? (
              timeline.map((event, index) => (
                <div className="timeline-event" key={index}>
                  <div className="timeline-dot" />

                  <div>
                    <strong>{event.type}</strong>
                    <p>{event.detail}</p>
                    <small>{formatDate(event.at)}</small>
                  </div>
                </div>
              ))
            ) : (
              <div className="empty-state compact">
                <Clock3 size={24} />
                <span>No activity recorded.</span>
              </div>
            )}
          </div>

          {conversationError && (
            <div className="alert error">
              {conversationError}
            </div>
          )}

          {selectedConversation.status !== "human_takeover" &&
            selectedConversation.status !== "opted_out" &&
            selectedConversation.status !== "closed" &&
            selectedConversation.status !== "resolved" && (
              <button
                className="primary-button full-width"
                type="button"
                onClick={handleTakeover}
                disabled={takeoverLoading}
              >
                <Headphones size={18} />

                {takeoverLoading
                  ? "Transferring..."
                  : "Transfer to human operator"}
              </button>
            )}

          {selectedConversation.status === "human_takeover" && (
            <div className="alert success">
              <CheckCircle2 size={18} />
              Human operator has taken over this conversation.
            </div>
          )}

        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">

      {renderSidebar()}

      <main className="main-content">

        {renderHeader()}

        <div className="page-content">
          {renderCurrentPage()}
        </div>

        <footer className="page-footer">
          <span>
            © 2026 Dellivery Rescue Platform
          </span>

          <span>
            {lastUpdated
              ? `Last updated ${lastUpdated.toLocaleTimeString()}`
              : "Waiting for data"}
          </span>
        </footer>

      </main>

      {renderShipmentDrawer()}
      {renderConversationDrawer()}

      {detailLoading && (
        <div className="loading-overlay">
          <div className="loading-card">
            <RefreshCw className="spin" size={25} />
            <strong>Loading conversation...</strong>
          </div>
        </div>
      )}

    </div>
  );
}

function createApplication() {
  const rootElement = document.getElementById("root");

  if (!rootElement) {
    throw new Error("Root element not found in index.html");
  }

  createRoot(rootElement).render(<App />);
}

createApplication();