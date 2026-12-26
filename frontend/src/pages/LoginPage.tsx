
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Database } from 'lucide-react';

export default function LoginPage() {
  const { login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState<'login'|'register'>('login');
  const [email, setEmail] = useState('admin@example.com');
  const [password, setPassword] = useState('changeme123');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setError(''); setLoading(true);
    try {
      if (mode === 'login') await login(email, password);
      else await register(email, password, name);
      nav('/');
    } catch (err: any) { setError(err.message || 'Failed'); }
    finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-6">
      <div className="w-full max-w-md card p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-brand-600 text-white flex items-center justify-center"><Database size={20}/></div>
          <div>
            <h1 className="text-xl font-semibold">RAG Platform</h1>
            <p className="text-sm text-slate-500">Sign in to your workspace</p>
          </div>
        </div>
        <form onSubmit={submit} className="space-y-4">
          {mode === 'register' && <div><label className="label">Full name</label><input className="input" value={name} onChange={e=>setName(e.target.value)} /></div>}
          <div><label className="label">Email</label><input className="input" type="email" value={email} onChange={e=>setEmail(e.target.value)} required /></div>
          <div><label className="label">Password</label><input className="input" type="password" value={password} onChange={e=>setPassword(e.target.value)} required /></div>
          {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">{error}</div>}
          <button className="btn-primary w-full justify-center" disabled={loading}>{loading ? 'Please wait...' : (mode === 'login' ? 'Sign in' : 'Create account')}</button>
        </form>
        <div className="mt-4 text-sm text-slate-600">
          {mode === 'login' ? (
            <button onClick={()=>setMode('register')} className="text-brand-600 hover:underline">Create an account</button>
          ) : (
            <button onClick={()=>setMode('login')} className="text-brand-600 hover:underline">Back to sign in</button>
          )}
        </div>
        <div className="mt-4 text-xs text-slate-500">Default admin: admin@example.com / changeme123</div>
      </div>
    </div>
  );
}
