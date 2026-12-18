import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/useAuth.js";
export default function ProtectedRoute({ allowedRoles }) {
  const { user, isAuthenticated } = useAuth();
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  if (
    allowedRoles &&
    !allowedRoles.some(
      (role) => role.toLowerCase() === user.role.toLowerCase()
    )
  ) {
    return <Navigate to="/unauthorized" replace />;
  }
  return <Outlet />;
}

