import { useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import "./UserManagement.css";
const ROLES = ["Admin", "Employee", "Viewer"];
export default function UserManagement() {
  const [users, setUsers] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "Employee",
  });
  const [roleChanges, setRoleChanges] = useState({});
  const [actionLoading, setActionLoading] = useState(null);
  useEffect(() => {
    let ignore = false;
    async function fetchUsers() {
      setLoading(true);
      setError("");
      try {
        const data = await apiRequest(
          `/users?page=${page}&page_size=10`
        );
        if (!ignore) {
          setUsers(data.items);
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
    fetchUsers();
    return () => {
      ignore = true;
    };
  }, [page, refreshKey]);
  function handleFormChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  }
  async function handleCreateUser(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setCreating(true);
    try {
      await apiRequest("/users", {
        method: "POST",
        body: form,
      });
      setForm({
        full_name: "",
        email: "",
        password: "",
        role: "Employee",
      });
      setPage(1);
      setSuccess("User created successfully.");
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }
  async function handleRoleUpdate(userId) {
    const role = roleChanges[userId];
    if (!role) return;
    setActionLoading(userId);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/users/${userId}/role`, {
        method: "PATCH",
        body: { role },
      });
      setSuccess("User role updated successfully.");
      setRoleChanges((current) => {
        const updated = { ...current };
        delete updated[userId];
        return updated;
      });
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  }
  async function handleStatusUpdate(user) {
    const action = user.is_active ? "deactivate" : "activate";
    if (!window.confirm(`Are you sure you want to ${action} this user?`)) {
      return;
    }
    setActionLoading(user.id);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/users/${user.id}/status`, {
        method: "PATCH",
        body: { is_active: !user.is_active },
      });
      setSuccess(`User ${action}d successfully.`);
      setRefreshKey((current) => current + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(null);
    }
  }
  return (
    <section className="user-management-page">
      <div className="user-management-heading">
        <div>
          <h1>User Management</h1>
          <p>Create users and manage their roles and account status.</p>
        </div>
      </div>
      {error && <div className="error-panel">{error}</div>}
      {success && <div className="user-success">{success}</div>}
      <div className="user-create-section">
        <h2>Create User</h2>
        <form onSubmit={handleCreateUser}>
          <div className="user-form-grid">
            <div className="user-form-field">
              <label htmlFor="full_name">Full Name</label>
              <input
                id="full_name"
                name="full_name"
                value={form.full_name}
                onChange={handleFormChange}
                maxLength={150}
                required
              />
            </div>
            <div className="user-form-field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                name="email"
                type="email"
                value={form.email}
                onChange={handleFormChange}
                required
              />
            </div>
            <div className="user-form-field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                value={form.password}
                onChange={handleFormChange}
                required
              />
            </div>
            <div className="user-form-field">
              <label htmlFor="role">Role</label>
              <select
                id="role"
                name="role"
                value={form.role}
                onChange={handleFormChange}
              >
                {ROLES.map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <button type="submit" disabled={creating}>
            {creating ? "Creating..." : "Create User"}
          </button>
        </form>
      </div>
      <div className="users-list-section">
        <div className="users-list-heading">
          <div>
            <h2>Users</h2>
            <p>Total users: {pagination?.total ?? 0}</p>
          </div>
        </div>
        {loading ? (
          <p>Loading users...</p>
        ) : (
          <>
            <div className="users-table-container">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Account Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.length === 0 ? (
                    <tr>
                      <td colSpan="5" className="users-empty">
                        No users found.
                      </td>
                    </tr>
                  ) : (
                    users.map((user) => (
                      <tr key={user.id}>
                        <td>{user.full_name}</td>
                        <td>{user.email}</td>
                        <td>
                          <div className="user-role-control">
                            <select
                              value={roleChanges[user.id] ?? user.role}
                              onChange={(event) =>
                                setRoleChanges((current) => ({
                                  ...current,
                                  [user.id]: event.target.value,
                                }))
                              }
                            >
                              {ROLES.map((role) => (
                                <option key={role} value={role}>
                                  {role}
                                </option>
                              ))}
                            </select>
                            {roleChanges[user.id] &&
                              roleChanges[user.id] !== user.role && (
                                <button
                                  type="button"
                                  className="user-save-button"
                                  disabled={actionLoading === user.id}
                                  onClick={() => handleRoleUpdate(user.id)}
                                >
                                  Save
                                </button>
                              )}
                          </div>
                        </td>
                        <td>
                          <span
                            className={`user-status ${
                              user.is_active ? "active" : "inactive"
                            }`}
                          >
                            {user.is_active ? "Active" : "Inactive"}
                          </span>
                        </td>
                        <td>
                          <button
                            type="button"
                            className={
                              user.is_active
                                ? "user-deactivate-button"
                                : "user-activate-button"
                            }
                            disabled={actionLoading === user.id}
                            onClick={() => handleStatusUpdate(user)}
                          >
                            {actionLoading === user.id
                              ? "Processing..."
                              : user.is_active
                                ? "Deactivate"
                                : "Activate"}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
            <div className="users-pagination">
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
      </div>
    </section>
  );
}