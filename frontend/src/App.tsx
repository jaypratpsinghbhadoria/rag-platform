import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './contexts/AuthContext';
import AppLayout from './layouts/AppLayout';
import DashboardPage from './pages/DashboardPage';
import DocumentsPage from './pages/DocumentsPage';
import ChatPage from './pages/ChatPage';
import EvaluationPage from './pages/EvaluationPage';
import SettingsPage from './pages/SettingsPage';

function Ready({ children }: { children: JSX.Element }) {
  const { user, loading } = useAuth();
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center bg-[#f7f7f8] text-slate-600">
      <div className="flex items-center gap-3"><div className="w-2 h-2 rounded-full bg-slate-400 animate-pulse"/>Preparing workspace…</div>
    </div>
  );
  if (!user) return (
    <div className="min-h-screen flex items-center justify-center bg-[#f7f7f8] p-6">
      <div className="card p-8 max-w-md w-full text-center">
        <h1 className="text-lg font-semibold mb-2">Workspace unavailable</h1>
        <p className="text-sm text-slate-500 mb-4">The backend is not reachable yet. Start the API server and refresh.</p>
        <button className="btn-primary" onClick={() => window.location.reload()}>Retry</button>
      </div>
    </div>
  );
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Ready><AppLayout /></Ready>}>
        <Route index element={<DocumentsPage />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="evaluation" element={<EvaluationPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="dashboard" element={<DashboardPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
