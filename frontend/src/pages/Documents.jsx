import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../services/api";
import { useAuth } from "../context/AuthContext";

const ROLES = [
  { id: 1, name: "Admin", description: "Administrative access" },
  { id: 2, name: "Employee", description: "Employee access" },
  { id: 3, name: "Viewer", description: "Read-only access" },
];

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

  // Document access management
  const [selectedDocument, setSelectedDocument] = useState(null);
  const [selectedRoleIds, setSelectedRoleIds] = useState([]);
  const [permissionLoading, setPermissionLoading] = useState(false);
  const [permissionLoaded, setPermissionLoaded] = useState(false);
  const [permissionSaving, setPermissionSaving] = useState(false);
  const [permissionError, setPermissionError] = useState("");
  const [permissionSuccess, setPermissionSuccess] = useState("");

  const userRole = user?.role?.toLowerCase();

  const canUpload = ["admin", "employee"].includes(userRole);
  const canManageAccess = userRole === "admin";

  useEffect(() => {
    let ignore = false;

    async function fetchDocuments() {
      setLoading(true);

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

  function closePermissionsModal() {
    if (permissionSaving) return;

    setSelectedDocument(null);
    setSelectedRoleIds([]);
    setPermissionLoading(false);
    setPermissionLoaded(false);
    setPermissionError("");
    setPermissionSuccess("");
  }

  async function handleManageAccess(document) {
    if (selectedDocument?.id === document.id) {
      closePermissionsModal();
      return;
    }

    setSelectedDocument(document);
    setSelectedRoleIds([]);
    setPermissionLoading(true);
    setPermissionLoaded(false);
    setPermissionError("");
    setPermissionSuccess("");

    try {
      const data = await apiRequest(
        `/documents/${document.id}/permissions`
      );

      // Ignore a response if the modal has since been closed
      // or another document has been selected.
      setSelectedRoleIds(data.role_ids.map(Number));
      setPermissionLoaded(true);
    } catch (err) {
      setPermissionError(err.message);
    } finally {
      setPermissionLoading(false);
    }
  }

  function handleRoleChange(roleId) {
    setSelectedRoleIds((current) =>
      current.includes(roleId)
        ? current.filter((id) => id !== roleId)
        : [...current, roleId]
    );

    setPermissionError("");
    setPermissionSuccess("");
  }

  async function handleSavePermissions() {
    if (!selectedDocument || !permissionLoaded || permissionSaving) {
      return;
    }

    setPermissionSaving(true);
    setPermissionError("");
    setPermissionSuccess("");

    try {
      const data = await apiRequest(
        `/documents/${selectedDocument.id}/permissions`,
        {
          method: "PATCH",
          body: {
            role_ids: selectedRoleIds,
          },
        }
      );

      setSelectedRoleIds(data.role_ids.map(Number));
      setPermissionSuccess(
        "Document access permissions updated successfully."
      );
    } catch (err) {
      setPermissionError(err.message);
    } finally {
      setPermissionSaving(false);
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
                  {canManageAccess && <th>Access</th>}
                </tr>
              </thead>

              <tbody>
                {documents.length === 0 ? (
                  <tr>
                    <td
                      colSpan={canManageAccess ? 7 : 6}
                      className="empty-documents"
                    >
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

                      {canManageAccess && (
                        <td>
                          <button
                            type="button"
                            className="manage-access-button"
                            onClick={() =>
                              handleManageAccess(document)
                            }
                          >
                            Manage Access
                          </button>
                        </td>
                      )}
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

      {/* Admin document access modal */}
      {canManageAccess && selectedDocument && (
        <div
          className="permissions-modal-overlay"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              closePermissionsModal();
            }
          }}
        >
          <div
            className="permissions-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="permissions-modal-title"
          >
            <div className="permissions-modal-header">
              <div>
                <span className="permissions-modal-label">
                  DOCUMENT SETTINGS
                </span>

                <h2 id="permissions-modal-title">
                  Manage Access
                </h2>

                <p>
                  Choose which roles can access this document.
                </p>
              </div>

              <button
                type="button"
                className="permissions-modal-close"
                onClick={closePermissionsModal}
                disabled={permissionSaving}
                aria-label="Close"
              >
                &times;
              </button>
            </div>

            <div className="permissions-document-info">
              <span className="permissions-document-icon">
                DOC
              </span>

              <div>
                <strong>{selectedDocument.title}</strong>
                <span>Document access permissions</span>
              </div>
            </div>

            <div className="permissions-modal-body">
              <h3>Who can access this document?</h3>

              {permissionLoading ? (
                <p className="permissions-loading">
                  Loading current permissions...
                </p>
              ) : permissionLoaded ? (
                <div className="permissions-role-list">
                  {ROLES.map((role) => (
                    <label
                      key={role.id}
                      className={`permissions-role-card ${
                        selectedRoleIds.includes(role.id)
                          ? "selected"
                          : ""
                      }`}
                    >
                      <div className="permissions-role-details">
                        <strong>{role.name}</strong>
                        <span>{role.description}</span>
                      </div>

                      <input
                        type="checkbox"
                        checked={selectedRoleIds.includes(role.id)}
                        onChange={() => handleRoleChange(role.id)}
                        disabled={permissionSaving}
                      />
                    </label>
                  ))}
                </div>
              ) : null}

              {permissionError && (
                <div className="error-panel">
                  {permissionError}
                </div>
              )}

              {permissionSuccess && (
                <div className="upload-success">
                  {permissionSuccess}
                </div>
              )}
            </div>

            <div className="permissions-modal-footer">
              <button
                type="button"
                className="permissions-cancel-button"
                onClick={closePermissionsModal}
                disabled={permissionSaving}
              >
                Cancel
              </button>

              <button
                type="button"
                className="permissions-save-button"
                onClick={handleSavePermissions}
                disabled={
                  permissionLoading ||
                  !permissionLoaded ||
                  permissionSaving
                }
              >
                {permissionSaving ? "Saving..." : "Save Changes"}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}