import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../services/api";
import "../styles/DocumentDetails.css";

function formatFileSize(bytes) {
  if (bytes == null) return "N/A";

  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(value) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Not available";

  return date.toLocaleString();
}

function StatusBadge({ status }) {
  if (!status) return <span>N/A</span>;

  const statusClass = status.toLowerCase().replace(/\s+/g, "-");

  return (
    <span className={`document-status ${statusClass}`}>
      {status}
    </span>
  );
}

export default function DocumentDetails() {
  const { documentId } = useParams();

  const [document, setDocument] = useState(null);
  const [processing, setProcessing] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;

    async function fetchDocumentDetails() {
      setLoading(true);
      setError("");

      try {
        const [documentData, processingData] = await Promise.all([
          apiRequest(`/documents/${documentId}`),
          apiRequest(`/documents/${documentId}/status`),
        ]);

        if (!ignore) {
          setDocument(documentData);
          setProcessing(processingData);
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

    fetchDocumentDetails();

    return () => {
      ignore = true;
    };
  }, [documentId]);

  if (loading) {
    return (
      <section className="document-details-page">
        <p>Loading document details...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="document-details-page">
        <div className="error-panel" role="alert">
          {error}
        </div>

        <Link to="/documents" className="back-documents-button">
          Back to Documents
        </Link>
      </section>
    );
  }

  if (!document) {
    return (
      <section className="document-details-page">
        <p>Document not found.</p>

        <Link to="/documents" className="back-documents-button">
          Back to Documents
        </Link>
      </section>
    );
  }

  const latestAttempt = processing?.latest_attempt;

  return (
    <section className="document-details-page">
      <div className="document-details-heading">
        <div>
          <h1>Document Details</h1>
          <p>View document information and processing history.</p>
        </div>

        <Link to="/documents" className="back-documents-button">
          Back to Documents
        </Link>
      </div>

      <div className="document-details-card">
        <h2>{document.title}</h2>

        <p className="details-filename">
          {document.original_filename}
        </p>

        <div className="document-details-grid">
          <div className="detail-item">
            <span>File Type</span>
            <strong>{document.file_type || "N/A"}</strong>
          </div>

          <div className="detail-item">
            <span>File Size</span>
            <strong>{formatFileSize(document.file_size)}</strong>
          </div>

          <div className="detail-item">
            <span>Uploaded By</span>
            <strong>{document.uploaded_by || "N/A"}</strong>
          </div>

          <div className="detail-item">
            <span>Processing Status</span>
            <StatusBadge status={document.processing_status} />
          </div>

          <div className="detail-item">
            <span>Created At</span>
            <strong>{formatDate(document.created_at)}</strong>
          </div>

          <div className="detail-item">
            <span>Updated At</span>
            <strong>{formatDate(document.updated_at)}</strong>
          </div>
        </div>

        {document.error_message && (
          <div className="processing-error">
            <h3>Processing Error</h3>
            <p>{document.error_message}</p>
          </div>
        )}
      </div>

      <div className="processing-details-card">
        <h2>Processing Details</h2>

        <div className="processing-current-status">
          <span>Current Processing Status</span>
          <StatusBadge
            status={processing?.processing_status}
          />
        </div>

        {processing?.error_message && (
          <div className="processing-error">
            <h3>Processing Error</h3>
            <p>{processing.error_message}</p>
          </div>
        )}

        <h3 className="attempt-heading">Latest Processing Attempt</h3>

        {latestAttempt ? (
          <div className="document-details-grid">
            <div className="detail-item">
              <span>Attempt Number</span>
              <strong>{latestAttempt.attempt_number}</strong>
            </div>

            <div className="detail-item">
              <span>Attempt Status</span>
              <StatusBadge status={latestAttempt.status} />
            </div>

            <div className="detail-item">
              <span>Started At</span>
              <strong>{formatDate(latestAttempt.started_at)}</strong>
            </div>

            <div className="detail-item">
              <span>Completed At</span>
              <strong>{formatDate(latestAttempt.completed_at)}</strong>
            </div>
          </div>
        ) : (
          <p className="no-attempt-message">
            No processing attempts are available for this document.
          </p>
        )}

        {latestAttempt?.error_message && (
          <div className="processing-error">
            <h3>Attempt Error</h3>
            <p>{latestAttempt.error_message}</p>
          </div>
        )}
      </div>
    </section>
  );
}