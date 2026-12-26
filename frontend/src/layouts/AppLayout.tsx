import { NavLink, Outlet } from 'react-router-dom';
import { Files, MessageSquare, Settings, BarChart3, Database, Gauge } from 'lucide-react';

const nav = [
  { to: '/', label: 'Documents', icon: Files },
  { to: '/chat', label: 'Chat', icon: MessageSquare },
  { to: '/evaluation', label: 'Evaluation', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
  { to: '/dashboard', label: 'Overview', icon: Gauge },
];

export default function AppLayout() {
  return (
    <div className="min-h-screen bg-[#f7f7f8] text-slate-900 flex">
      <aside className="w-[240px] bg-white border-r border-slate-200/80 flex flex-col">
        <div className="px-6 py-6 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-slate-900 text-white flex items-center justify-center shadow-sm"><Database size={17} /></div>
            <div>
              <div className="font-semibold tracking-tight text-[15px]">RAG Workspace</div>
              <div className="text-[11px] text-slate-500 mt-0.5">Document intelligence</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {nav.map(item => {
            const Icon = item.icon;
            return (
              <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({isActive}) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-colors ${isActive ? 'bg-slate-900 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'}`
              }>
                <Icon size={17} /> {item.label}
              </NavLink>
            );
          })}
        </nav>
        <div className="p-4 border-t border-slate-100">
          <div className="px-3 py-3 rounded-xl bg-slate-50 border border-slate-100">
            <div className="text-[11px] font-medium text-slate-500 uppercase tracking-wide">Workspace</div>
            <div className="text-sm text-slate-700 mt-1">Local environment</div>
          </div>
        </div>
      </aside>
      <main className="flex-1 min-w-0">
        <div className="max-w-[1400px] mx-auto p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
