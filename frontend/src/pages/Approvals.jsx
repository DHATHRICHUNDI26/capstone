import { useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";
import "./Approvals.css";
export default function Approvals() {
  const { user } = useAuth();
  const isAdmin = user?.role?.toLowerCase() === "admin";
  const [approvals, setApprovals] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [expandedId, setExpandedId] = useState(null);
  const [details, setDetails] = useState({});
  const [detailsLoading, setDetailsLoading] = useState(null);
  const [rejectingId, setRejectingId] = useState(null);
  const [rejectionReason, setRejectionReason] = useState("");
  const [actionLoading, setActionLoading] = useState(null);
  const [actionError, setActionError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  useEffect(() => {
    let ignore = false;
    async function fetchApprovals() {
      setLoading(true);
      setError("");
      try {
        const params = new URLSearchParams({
          page: String(page),
          page_size: "10",
        });
        if (statusFilter) {
          params.set("status", statusFilter);
        }
        const data = await apiRequest(`/approvals?${params.toString()}`);
        if (!ignore) {
          setApprovals(data.items);
          setPagination(data);
        }
      } catch (err) {
        if (!ignore) {
          setError(err.message);
        }
      } finally {
        if (!ignore) {
          setLoading(false);
        }
      }
    }
    fetchApprovals();
    return () => {
      ignore = true;
    };
  }, [page, statusFilter, refreshKey]);
  async function toggleDetails(approvalId) {
    if (expandedId === approvalId) {
      setExpandedId(null);
      return;
    }
    setExpandedId(approvalId);
    if (details[approvalId]) {
      return;
    }
    setDetailsLoading(approvalId);
    try {
      const data = await apiRequest(`/approvals/${approvalId}`);
      setDetails((current) => ({
        ...current,
        [approvalId]: data,
      }));
    } catch (err) {
      setActionError(err.message);
    } finally {
      setDetailsLoading(null);
    }
  }
  async function handleApprove(approvalId) {
    const confirmed = window.confirm(
      "Approve this proposal and create a support request?"
    );
    if (!confirmed) return;
    setActionLoading(approvalId);
    setActionError("");
    setSuccessMessage("");
    try {
      await apiRequest(`/approvals/${approvalId}/approve`, {
        method: "POST",
      });
      setSuccessMessage("Proposal approved and support request created.");
      setDetails((current) => {
        const updated = { ...current };
        delete updated[approvalId];
        return updated;
      });
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setActionLoading(null);
    }
  }
  async function handleReject(approvalId) {
    if (!rejectionReason.trim()) {
      setActionError("Please provide a rejection reason.");
      return;
    }
    setActionLoading(approvalId);
    setActionError("");
    setSuccessMessage("");
    try {
      await apiRequest(`/approvals/${approvalId}/reject`, {
        method: "POST",
        body: { reason: rejectionReason.trim() },
      });
      setSuccessMessage("Proposal rejected.");
      setRejectingId(null);
      setRejectionReason("");
      setDetails((current) => {
        const updated = { ...current };
        delete updated[approvalId];
        return updated;
      });
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setActionLoading(null);
    }
  }
  function formatDate(value) {
    if (!value) return "�";
    return new Date(value).toLocaleString();
  }
  function formatPayload(payload) {
    if (!payload) return [];
    return Object.entries(payload).filter(
      ([, value]) => value !== null && value !== undefined && value !== ""
    );
  }
  return (
    <section className="approvals-page">
      <div className="approvals-heading">
        <div>
          <h1>Approvals</h1>
          <p>
            {isAdmin
              ? "Review employee support request proposals."
              : "Track the status of your submitted support request proposals."}
          </p>
        </div>
      </div>
      <div className="approvals-toolbar">
        <label htmlFor="approval-status-filter">Filter by status</label>
        <select
          id="approval-status-filter"
          value={statusFilter}
          onChange={(event) => {
            setStatusFilter(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
      {error && <div className="error-panel">{error}</div>}
      {actionError && <div className="error-panel">{actionError}</div>}
      {successMessage && (
        <div className="approval-success">{successMessage}</div>
      )}
      {loading ? (
        <p>Loading approvals...</p>
      ) : approvals.length === 0 ? (
        <div className="approvals-empty">
          No approval proposals found.
        </div>
      ) : (
        <>
          <div className="approvals-list">
            {approvals.map((approval) => {
              const payloadEntries = formatPayload(approval.request_payload);
              const detail = details[approval.id];
              return (
                <article className="approval-card" key={approval.id}>
                  <div className="approval-card-header">
                    <div>
                      <span className="approval-id">
                        Proposal ID: {approval.id}
                      </span>
                      <span
                        className={`approval-status ${approval.status}`}
                      >
                        {approval.status}
                      </span>
                    </div>
                    <span className="approval-date">
                      {formatDate(approval.created_at)}
                    </span>
                  </div>
                  <div className="approval-payload">
                    {payloadEntries.map(([key, value]) => (
                      <div className="approval-field" key={key}>
                        <strong>
                          {key.replace(/_/g, " ")}
                        </strong>
                        <span>
                          {typeof value === "object"
                            ? JSON.stringify(value)
                            : String(value)}
                        </span>
                      </div>
                    ))}
                  </div>
                  {approval.support_request_id && (
                    <div className="generated-ticket">
                      <strong>Support Request ID:</strong>
                      <span>{approval.support_request_id}</span>
                    </div>
                  )}
                  <button
                    type="button"
                    className="approval-details-button"
                    onClick={() => toggleDetails(approval.id)}
                  >
                    {expandedId === approval.id
                      ? "Hide decision details"
                      : "View decision details"}
                  </button>
                  {expandedId === approval.id && (
                    <div className="approval-detail-panel">
                      {detailsLoading === approval.id ? (
                        <p>Loading details...</p>
                      ) : detail ? (
                        <>
                          <p>
                            <strong>Decision date:</strong>{" "}
                            {formatDate(detail.decision_at)}
                          </p>
                          {detail.rejection_reason && (
                            <p>
                              <strong>Rejection reason:</strong>{" "}
                              {detail.rejection_reason}
                            </p>
                          )}
                          {detail.reviewed_by && (
                            <p>
                              <strong>Reviewed by:</strong>{" "}
                              {detail.reviewed_by}
                            </p>
                          )}
                        </>
                      ) : (
                        <p>Decision details could not be loaded.</p>
                      )}
                    </div>
                  )}
                  {isAdmin && approval.status === "pending" && (
                    <div className="approval-actions">
                      <button
                        type="button"
                        className="approve-button"
                        disabled={actionLoading === approval.id}
                        onClick={() => handleApprove(approval.id)}
                      >
                        {actionLoading === approval.id
                          ? "Processing..."
                          : "Approve"}
                      </button>
                      <button
                        type="button"
                        className="reject-button"
                        disabled={actionLoading === approval.id}
                        onClick={() => {
                          setRejectingId(
                            rejectingId === approval.id
                              ? null
                              : approval.id
                          );
                          setRejectionReason("");
                          setActionError("");
                        }}
                      >
                        Reject
                      </button>
                    </div>
                  )}
                  {isAdmin && rejectingId === approval.id && (
                    <div className="rejection-form">
                      <label htmlFor={`reason-${approval.id}`}>
                        Rejection reason
                      </label>
                      <textarea
                        id={`reason-${approval.id}`}
                        value={rejectionReason}
                        onChange={(event) =>
                          setRejectionReason(event.target.value)
                        }
                        maxLength={5000}
                        rows={3}
                        placeholder="Explain why this proposal is being rejected."
                      />
                      <button
                        type="button"
                        className="reject-button"
                        disabled={actionLoading === approval.id}
                        onClick={() => handleReject(approval.id)}
                      >
                        {actionLoading === approval.id
                          ? "Submitting..."
                          : "Submit Rejection"}
                      </button>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
          <div className="approvals-pagination">
            <button
              disabled={page <= 1}
              onClick={() => setPage((current) => current - 1)}
            >
              Previous
            </button>
            <span>
              Page {pagination?.page ?? page} of{" "}
              {pagination?.total_pages ?? 1}
            </span>
            <button
              disabled={page >= (pagination?.total_pages ?? 1)}
              onClick={() => setPage((current) => current + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </section>
  );
}
