
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { FileText, Database, MessageSquare, AlertTriangle, CheckCircle, Clock } from 'lucide-react';

function Stat({ label, value, icon: Icon, tone='slate' }: any) {
  const tones: any = { slate: 'bg-slate-100 text-slate-700', green: 'bg-green-100 text-green-700', amber: 'bg-amber-100 text-amber-700', blue: 'bg-blue-100 text-blue-700' };
  return <div className="card p-5 flex items-center gap-4">
    <div className={`w-11 h-11 rounded-lg flex items-center justify-center ${tones[tone]}`}><Icon size={20}/></div>
    <div><div className="text-2xl font-semibold">{value}</div><div className="text-sm text-slate-500">{label}</div></div>
  </div>;
}

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({ queryKey: ['overview'], queryFn: api.overview, refetchInterval: 5000 });
  if (isLoading) return <div>Loading dashboard...</div>;
  if (error) return <div className="text-red-600">Failed to load dashboard: {(error as any).message}</div>;
  const d = data || {};
  const chartData = [
    { name: 'Indexed', value: d.indexed_documents || 0 },
    { name: 'Failed', value: d.failed_documents || 0 },
    { name: 'Processing', value: d.processing_documents || 0 },
    { name: 'Chunks', value: d.total_chunks || 0 },
    { name: 'Questions', value: d.total_questions || 0 },
  ];
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <p className="text-slate-500">Overview of your RAG knowledge platform.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <Stat label="Total documents" value={d.total_documents ?? 0} icon={FileText} tone="blue" />
        <Stat label="Indexed documents" value={d.indexed_documents ?? 0} icon={CheckCircle} tone="green" />
        <Stat label="Failed documents" value={d.failed_documents ?? 0} icon={AlertTriangle} tone="amber" />
        <Stat label="Total chunks" value={d.total_chunks ?? 0} icon={Database} tone="slate" />
        <Stat label="Conversations" value={d.total_conversations ?? 0} icon={MessageSquare} tone="blue" />
        <Stat label="Questions asked" value={d.total_questions ?? 0} icon={MessageSquare} tone="slate" />
        <Stat label="Avg latency (ms)" value={Math.round(d.avg_latency_ms ?? 0)} icon={Clock} tone="slate" />
        <Stat label="Security events" value={d.security_events ?? 0} icon={AlertTriangle} tone="amber" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="font-semibold mb-4">System stats</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#2563eb" radius={[6,6,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <h2 className="font-semibold mb-4">Recent ingestion activity</h2>
          <div className="space-y-3">
            {(d.recent_documents || []).length === 0 && <div className="text-sm text-slate-500">No documents yet. Upload documents to get started.</div>}
            {(d.recent_documents || []).map((doc: any) => (
              <div key={doc.id} className="flex items-center justify-between border-b border-slate-100 pb-2 last:border-0">
                <div>
                  <div className="text-sm font-medium">{doc.filename}</div>
                  <div className="text-xs text-slate-500">{new Date(doc.created_at).toLocaleString()}</div>
                  {doc.error && <div className="text-xs text-red-600">{doc.error}</div>}
                </div>
                <span className={`text-xs px-2 py-1 rounded-full ${doc.status==='indexed'?'bg-green-100 text-green-700': doc.status==='failed'?'bg-red-100 text-red-700':'bg-amber-100 text-amber-700'}`}>{doc.status}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h2 className="font-semibold mb-2">Last evaluation</h2>
        {d.last_evaluation ? (
          <div className="text-sm text-slate-700 space-y-1">
            <div>Status: <span className="font-medium">{d.last_evaluation.status}</span></div>
            <div>Run ID: {d.last_evaluation.id}</div>
            <div>Time: {new Date(d.last_evaluation.created_at).toLocaleString()}</div>
            {d.last_evaluation.metrics?.generation && <div className="text-slate-600">Faithfulness: {d.last_evaluation.metrics.generation.faithfulness_mean ?? 'n/a'} | Answer correctness: {d.last_evaluation.metrics.generation.answer_correctness_mean ?? 'n/a'}</div>}
          </div>
        ) : <div className="text-sm text-slate-500">No evaluations run yet. Go to Evaluation to run one.</div>}
      </div>
    </div>
  );
}
