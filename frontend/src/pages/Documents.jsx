import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function Documents() {
  const { user } = useAuth();

  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const canUpload = ["admin", "employee"].includes(
    user?.role?.toLowerCase()
  );

  useEffect(() => {
    let ignore = false;

    async function fetchDocuments() {
      try {
        const data = await apiRequest(
          `/documents?page=${page}&page_size=10`
        );

        if (!ignore) {
          setDocuments(data.items);
          setPagination(data);
          setError("");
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

    fetchDocuments();

    return () => {
      ignore = true;
    };
  }, [page, refreshKey]);

  function formatFileSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  async function handleUpload(event) {
    event.preventDefault();

    setUploadError("");
    setUploadSuccess("");

    if (!selectedFile) {
      setUploadError("Please select a file.");
      return;
    }

    const allowedExtensions = [".pdf", ".txt"];

    const extension = selectedFile.name
      .substring(selectedFile.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setUploadError("Only PDF and TXT files are allowed.");
      return;
    }

    const MAX_FILE_SIZE = 10 * 1024 * 1024;

    if (selectedFile.size > MAX_FILE_SIZE) {
      setUploadError("File size must not exceed 10 MiB.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    setUploading(true);

    try {
      await apiRequest("/documents", {
        method: "POST",
        body: formData,
      });

      setSelectedFile(null);
      event.target.reset();

      setUploadSuccess("Document uploaded successfully.");
      setPage(1);
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  }

  return (
    <section className="documents-page">
      <div className="documents-heading">
        <div>
          <h1>Documents</h1>
          <p>
            Manage and explore your organization's knowledge documents.
          </p>
        </div>
      </div>

      {canUpload && (
        <div className="document-upload-section">
          <h2>Upload Document</h2>
          <p>Upload a PDF or TXT file. Maximum size: 10 MiB.</p>

          <form onSubmit={handleUpload}>
            <input
              type="file"
              accept=".pdf,.txt,application/pdf,text/plain"
              onChange={(event) => {
                setSelectedFile(event.target.files?.[0] || null);
                setUploadError("");
                setUploadSuccess("");
              }}
              disabled={uploading}
            />

            <button
              type="submit"
              disabled={uploading || !selectedFile}
            >
              {uploading ? "Uploading..." : "Upload Document"}
            </button>
          </form>

          {uploadError && (
            <div className="error-panel">{uploadError}</div>
          )}

          {uploadSuccess && (
            <div className="upload-success">{uploadSuccess}</div>
          )}
        </div>
      )}

      {error && <div className="error-panel">{error}</div>}

      {loading ? (
        <p>Loading documents...</p>
      ) : (
        <>
          <div className="documents-summary">
            <span>Total Documents</span>
            <strong>{pagination?.total ?? 0}</strong>
          </div>

          <div className="documents-table-container">
            <table className="documents-table">
              <thead>
                <tr>
                  <th>Document</th>
                  <th>File Type</th>
                  <th>File Size</th>
                  <th>Uploaded By</th>
                  <th>Processing Status</th>
                  <th>Created At</th>
                </tr>
              </thead>

              <tbody>
                {documents.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="empty-documents">
                      No documents found.
                    </td>
                  </tr>
                ) : (
                  documents.map((document) => (
                    <tr key={document.id}>
                      <td>
                        <Link
                          to={`/documents/${document.id}`}
                          className="document-title-link"
                        >
                          {document.title}
                        </Link>

                        <span className="document-filename">
                          {document.original_filename}
                        </span>
                      </td>

                      <td>{document.file_type}</td>

                      <td>{formatFileSize(document.file_size)}</td>

                      <td>{document.uploaded_by}</td>

                      <td>
                        <span
                          className={`document-status ${document.processing_status
                            .toLowerCase()
                            .replace(/\s+/g, "-")}`}
                        >
                          {document.processing_status}
                        </span>
                      </td>

                      <td>
                        {new Date(
                          document.created_at
                        ).toLocaleDateString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="documents-pagination">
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