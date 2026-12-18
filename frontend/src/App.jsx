import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext.jsx";
import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import KnowledgeAssistant from "./pages/KnowledgeAssistant";
import Documents from "./pages/Documents";
import DocumentDetails from "./pages/DocumentDetails";
import SupportAssistant from "./pages/SupportAssistant";
import Approvals from "./pages/Approvals";
import UserManagement from "./pages/UserManagement";
import AdminDashboard from "./pages/AdminDashboard";
function Unauthorized() {
  return (
    <div>
      <h1>Access Denied</h1>
      <p>You do not have permission to access this page.</p>
    </div>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/unauthorized" element={<Unauthorized />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<Layout />}>
              <Route path="/" element={<KnowledgeAssistant />} />
              <Route path="/documents" element={<Documents />} />
              <Route
                path="/documents/:documentId"
                element={<DocumentDetails />}
              />
              <Route
                element={
                  <ProtectedRoute allowedRoles={["admin", "employee"]} />
                }
              >
                <Route path="/approvals" element={<Approvals />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={["admin"]} />}>
                <Route path="/users" element={<UserManagement />} />
              </Route>
              <Route element={<ProtectedRoute allowedRoles={["admin"]} />}>
  <Route path="/users" element={<UserManagement />} />
  <Route path="/admin" element={<AdminDashboard />} />
</Route>
            </Route>
            <Route
              path="/support"
              element={<ProtectedRoute allowedRoles={["employee"]} />}
            >
              <Route index element={<SupportAssistant />} />
            </Route>
          </Route>
          <Route path="*" element={<Unauthorized />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}