import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth.js";
export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }
  const links = [
    { path: "/", label: "Knowledge Assistant", roles: ["admin", "employee", "viewer"] },
    { path: "/documents", label: "Documents", roles: ["admin", "employee", "viewer"] },
    { path: "/support", label: "Support Assistant", roles: ["employee"] },
    { path: "/approvals", label: "Approvals", roles: ["admin", "employee"] },
    { path: "/users", label: "User Management", roles: ["admin"] },
    { path: "/admin", label: "Admin Dashboard", roles: ["admin"] },
    { path: "/admin/logs", label: "Admin Logs", roles: ["admin"] },
  ];
  const role = user.role.toLowerCase();
  return (
    <div className="app-layout">
      <header className="app-header">
        <h2>Enterprise AI Assistant</h2>
        <div className="user-info">
          <span>{user.full_name} ({user.role})</span>
          <button onClick={handleLogout}>Logout</button>
        </div>
      </header>
      <nav className="app-nav">
        {links
          .filter((link) => link.roles.includes(role))
          .map((link) => (
            <NavLink
              key={link.path}
              to={link.path}
              end={link.path === "/"}
            >
              {link.label}
            </NavLink>
          ))}
      </nav>
      <main className="page-content">
        <Outlet />
      </main>
    </div>
  );
}

