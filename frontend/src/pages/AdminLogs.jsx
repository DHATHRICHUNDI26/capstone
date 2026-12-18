import { useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import "./AdminLogs.css";

const LOG_SECTIONS = [
  { id: "ai-usage", label: "AI Usage" },
  { id: "audit", label: "Audit Logs" },
  { id: "processing", label: "Document Processing" },
];

const INITIAL_FILTERS = {
  start_date: "",
  end_date: "",
  model_name: "",
  operation: "",
  ai_status: "",
  action: "",
  entity_type: "",
  processing_status: "",
  document_id: "",
};

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString();
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  return value;
}

function StatusBadge({ status }) {
  return (
    <span className={`logs-status logs-status-${status || "unknown"}`}>
      {formatValue(status)}
    </span>
  );
}

function Pagination({ data, onPageChange, loading }) {
  if (!data || data.total_pages <= 1) return null;

  return (
    <div className="logs-pagination">
      <span>
        Page {data.page} of {data.total_pages} ({data.total} records)
      </span>

      <div>
        <button
          type="button"
          onClick={() => onPageChange(data.page - 1)}
          disabled={loading || data.page <= 1}
        >
          Previous
        </button>

        <button
          type="button"
          onClick={() => onPageChange(data.page + 1)}
          disabled={loading || data.page >= data.total_pages}
        >
          Next
        </button>
      </div>
    </div>
  );
}

function MetricCard({ label, value }) {
  return (
    <article className="logs-metric-card">
      <span>{label}</span>
      <strong>{(value ?? 0).toLocaleString()}</strong>
    </article>
  );
}

function AILogTable({ items }) {
  return (
    <div className="logs-table-wrapper">
      <table className="logs-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Model</th>
            <th>Operation</th>
            <th>Input Tokens</th>
            <th>Output Tokens</th>
            <th>Total Tokens</th>
            <th>Latency</th>
            <th>Status</th>
            <th>User ID</th>
          </tr>
        </thead>

        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td>{formatDate(item.created_at)}</td>
              <td>{formatValue(item.model_name)}</td>
              <td>{formatValue(item.operation)}</td>
              <td>{formatValue(item.input_tokens)}</td>
              <td>{formatValue(item.output_tokens)}</td>
              <td>{formatValue(item.total_tokens)}</td>
              <td>{formatValue(item.latency_ms)} ms</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td className="logs-id">{formatValue(item.user_id)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AuditLogTable({ items }) {
  return (
    <div className="logs-table-wrapper">
      <table className="logs-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Action</th>
            <th>Entity Type</th>
            <th>Entity ID</th>
            <th>User ID</th>
            <th>IP Address</th>
            <th>Details</th>
          </tr>
        </thead>

        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td>{formatDate(item.created_at)}</td>
              <td>{formatValue(item.action)}</td>
              <td>{formatValue(item.entity_type)}</td>
              <td className="logs-id">{formatValue(item.entity_id)}</td>
              <td className="logs-id">{formatValue(item.user_id)}</td>
              <td>{formatValue(item.ip_address)}</td>
              <td>
                {item.details ? (
                  <details className="logs-details">
                    <summary>View details</summary>
                    <pre>{JSON.stringify(item.details, null, 2)}</pre>
                  </details>
                ) : (
                  "—"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ProcessingLogTable({ items }) {
  return (
    <div className="logs-table-wrapper">
      <table className="logs-table">
        <thead>
          <tr>
            <th>Started</th>
            <th>Document</th>
            <th>Filename</th>
            <th>Attempt</th>
            <th>Status</th>
            <th>Completed</th>
            <th>Error</th>
          </tr>
        </thead>

        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td>{formatDate(item.started_at)}</td>
              <td>{formatValue(item.document_title)}</td>
              <td>{formatValue(item.original_filename)}</td>
              <td>{item.attempt_number}</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td>{formatDate(item.completed_at)}</td>
              <td className="logs-error-message">
                {formatValue(item.error_message)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function AdminLogs() {
  const [activeSection, setActiveSection] = useState("ai-usage");
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadLogs() {
      setLoading(true);
      setError("");

      const params = new URLSearchParams({
        page: String(page),
        page_size: "20",
      });

      if (appliedFilters.start_date) {
        params.set(
          "start_date",
          `${appliedFilters.start_date}T00:00:00`,
        );
      }

      if (appliedFilters.end_date) {
        params.set(
          "end_date",
          `${appliedFilters.end_date}T23:59:59`,
        );
      }

      let endpoint;

      if (activeSection === "ai-usage") {
        endpoint = "/admin/ai-usage";

        if (appliedFilters.model_name) {
          params.set("model_name", appliedFilters.model_name);
        }

        if (appliedFilters.operation) {
          params.set("operation", appliedFilters.operation);
        }

        if (appliedFilters.ai_status) {
          params.set("status", appliedFilters.ai_status);
        }
      } else if (activeSection === "audit") {
        endpoint = "/admin/audit-logs";

        if (appliedFilters.action) {
          params.set("action", appliedFilters.action);
        }

        if (appliedFilters.entity_type) {
          params.set("entity_type", appliedFilters.entity_type);
        }
      } else {
        endpoint = "/admin/document-processing-logs";

        if (appliedFilters.processing_status) {
          params.set("status", appliedFilters.processing_status);
        }

        if (appliedFilters.document_id) {
          params.set("document_id", appliedFilters.document_id);
        }
      }

      try {
        const result = await apiRequest(
          `${endpoint}?${params.toString()}`,
        );

        if (!cancelled) {
          setData(result);
        }
      } catch (err) {
        if (!cancelled) {
          setData(null);
          setError(err.message || "Unable to load logs.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadLogs();

    return () => {
      cancelled = true;
    };
  }, [activeSection, page, appliedFilters]);

  function updateFilter(event) {
    const { name, value } = event.target;

    setFilters((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function applyFilters(event) {
    event.preventDefault();
    setPage(1);
    setAppliedFilters({ ...filters });
  }

  function resetFilters() {
    setFilters({ ...INITIAL_FILTERS });
    setAppliedFilters({ ...INITIAL_FILTERS });
    setPage(1);
  }

  function changeSection(section) {
    setActiveSection(section);
    setPage(1);
    setData(null);
    setError("");
  }

  const items = data?.items || [];

  return (
    <section className="admin-logs-page">
      <div className="admin-logs-heading">
        <div>
          <h1>Admin Logs</h1>
          <p>
            Monitor AI usage, application activity, and document processing.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setPage(1);
            setAppliedFilters({ ...appliedFilters });
          }}
          disabled={loading}
        >
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      <div className="logs-tabs" role="tablist" aria-label="Log categories">
        {LOG_SECTIONS.map((section) => (
          <button
            key={section.id}
            type="button"
            role="tab"
            aria-selected={activeSection === section.id}
            className={
              activeSection === section.id ? "active" : ""
            }
            onClick={() => changeSection(section.id)}
          >
            {section.label}
          </button>
        ))}
      </div>

      <form className="logs-filter-panel" onSubmit={applyFilters}>
        <div className="logs-filter-grid">
          <label>
            Start Date
            <input
              type="date"
              name="start_date"
              value={filters.start_date}
              max={filters.end_date || undefined}
              onChange={updateFilter}
            />
          </label>

          <label>
            End Date
            <input
              type="date"
              name="end_date"
              value={filters.end_date}
              min={filters.start_date || undefined}
              onChange={updateFilter}
            />
          </label>

          {activeSection === "ai-usage" && (
            <>
              <label>
                Model Name
                <input
                  name="model_name"
                  value={filters.model_name}
                  onChange={updateFilter}
                  placeholder="Filter by model"
                />
              </label>

              <label>
                Operation
                <input
                  name="operation"
                  value={filters.operation}
                  onChange={updateFilter}
                  placeholder="Filter by operation"
                />
              </label>

              <label>
                Status
                <select
                  name="ai_status"
                  value={filters.ai_status}
                  onChange={updateFilter}
                >
                  <option value="">All statuses</option>
                  <option value="success">Success</option>
                  <option value="failure">Failure</option>
                </select>
              </label>
            </>
          )}

          {activeSection === "audit" && (
            <>
              <label>
                Action
                <input
                  name="action"
                  value={filters.action}
                  onChange={updateFilter}
                  placeholder="Filter by action"
                />
              </label>

              <label>
                Entity Type
                <input
                  name="entity_type"
                  value={filters.entity_type}
                  onChange={updateFilter}
                  placeholder="Filter by entity"
                />
              </label>
            </>
          )}

          {activeSection === "processing" && (
            <>
              <label>
                Status
                <select
                  name="processing_status"
                  value={filters.processing_status}
                  onChange={updateFilter}
                >
                  <option value="">All statuses</option>
                  <option value="processing">Processing</option>
                  <option value="completed">Completed</option>
                  <option value="failed">Failed</option>
                </select>
              </label>

              <label>
                Document ID
                <input
                  name="document_id"
                  value={filters.document_id}
                  onChange={updateFilter}
                  placeholder="Document UUID"
                />
              </label>
            </>
          )}
        </div>

        <div className="logs-filter-actions">
          <button type="submit" disabled={loading}>
            Apply Filters
          </button>

          <button
            type="button"
            className="logs-reset-button"
            onClick={resetFilters}
            disabled={loading}
          >
            Reset
          </button>
        </div>
      </form>

      {activeSection === "ai-usage" && data?.summary && (
        <section className="logs-summary">
          <h2>Usage Summary</h2>

          <div className="logs-metrics-grid">
            <MetricCard
              label="Total Requests"
              value={data.summary.total_requests}
            />
            <MetricCard
              label="Successful"
              value={data.summary.successful_requests}
            />
            <MetricCard
              label="Failed"
              value={data.summary.failed_requests}
            />
            <MetricCard
              label="Total Tokens"
              value={data.summary.total_tokens}
            />
            <MetricCard
              label="Average Latency"
              value={`${data.summary.average_latency_ms} ms`}
            />
          </div>

          <p className="logs-note">
            Financial cost tracking is not configured.
          </p>
        </section>
      )}

      <section className="logs-results">
        <div className="logs-results-heading">
          <h2>
            {LOG_SECTIONS.find(
              (section) => section.id === activeSection,
            )?.label}
          </h2>

          {data && (
            <span>{data.total} records found</span>
          )}
        </div>

        {loading && (
          <p className="logs-loading">Loading logs...</p>
        )}

        {!loading && error && (
          <div className="logs-error">
            <p>{error}</p>
            <button
              type="button"
              onClick={() => setAppliedFilters({ ...appliedFilters })}
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="logs-empty">
            No records found for the selected filters.
          </div>
        )}

        {!loading && !error && items.length > 0 && (
          <>
            {activeSection === "ai-usage" && (
              <AILogTable items={items} />
            )}

            {activeSection === "audit" && (
              <AuditLogTable items={items} />
            )}

            {activeSection === "processing" && (
              <ProcessingLogTable items={items} />
            )}

            <Pagination
              data={data}
              onPageChange={setPage}
              loading={loading}
            />
          </>
        )}
      </section>
    </section>
  );
}