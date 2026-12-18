import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import "./AdminDashboard.css";

function MetricCard({ label, value, description }) {
  return (
    <article className="admin-metric-card">
      <p>{label}</p>
      <strong>{(value ?? 0).toLocaleString()}</strong>
      {description && <span>{description}</span>}
    </article>
  );
}

export default function AdminDashboard() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await apiRequest("/admin/dashboard");
      setDashboard(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function fetchDashboard() {
      try {
        const data = await apiRequest("/admin/dashboard");

        if (!cancelled) {
          setDashboard(data);
          setError("");
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    fetchDashboard();

    return () => {
      cancelled = true;
    };
  }, []);

  if (loading && !dashboard) {
    return <p className="admin-loading">Loading admin dashboard...</p>;
  }

  if (error && !dashboard) {
    return (
      <section className="admin-dashboard-page">
        <div className="admin-error">{error}</div>
        <button onClick={loadDashboard}>Retry</button>
      </section>
    );
  }

  if (!dashboard) return null;

  const usage = dashboard.ai_usage;

  return (
    <section className="admin-dashboard-page">
      <div className="admin-dashboard-heading">
        <div>
          <h1>Admin Dashboard</h1>
          <p>Overview of users, documents, approvals, and AI activity.</p>
        </div>

        <button onClick={loadDashboard} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && <div className="admin-error">{error}</div>}

      <section className="admin-dashboard-section">
        <h2>Application Overview</h2>

        <div className="admin-metrics-grid">
          <MetricCard label="Total Users" value={dashboard.total_users} />
          <MetricCard label="Active Users" value={dashboard.active_users} />
          <MetricCard
            label="Total Documents"
            value={dashboard.total_documents}
          />
          <MetricCard
            label="Pending Approvals"
            value={dashboard.pending_approvals}
          />
        </div>
      </section>

      <section className="admin-dashboard-section">
        <h2>AI Usage Overview</h2>

        <div className="admin-metrics-grid">
          <MetricCard label="Total Requests" value={usage.total_requests} />
          <MetricCard
            label="Successful Requests"
            value={usage.successful_requests}
          />
          <MetricCard
            label="Failed Requests"
            value={usage.failed_requests}
          />
          <MetricCard
            label="Average Latency"
            value={usage.average_latency_ms}
            description="Milliseconds"
          />
          <MetricCard label="Input Tokens" value={usage.input_tokens} />
          <MetricCard label="Output Tokens" value={usage.output_tokens} />
          <MetricCard label="Total Tokens" value={usage.total_tokens} />
        </div>
      </section>

      <p className="admin-dashboard-note">
        AI usage figures reflect recorded operations. Financial cost tracking
        is not configured.
      </p>
    </section>
  );
}