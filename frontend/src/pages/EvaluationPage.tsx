
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Play, RefreshCw } from 'lucide-react';

export default function EvaluationPage() {
  const qc = useQueryClient();
  const { data: runs, isLoading } = useQuery({ queryKey: ['evalRuns'], queryFn: api.listEvaluations });
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const [report, setReport] = useState<any>(null);

  const run = async () => {
    setRunning(true); setError('');
    try {
      const r = await api.runEvaluation({ name: 'manual-run' });
      setReport(r);
      qc.invalidateQueries({ queryKey: ['evalRuns'] });
    } catch (e: any) { setError(e.message); }
    finally { setRunning(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Evaluation</h1>
          <p className="text-slate-500">Run retrieval and generation benchmarks against the indexed workspace.</p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary" onClick={()=>qc.invalidateQueries({queryKey:['evalRuns']})}><RefreshCw size={16}/> Refresh</button>
          <button className="btn-primary" onClick={run} disabled={running}><Play size={16}/>{running ? 'Running...' : 'Run evaluation'}</button>
        </div>
      </div>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 border border-red-200 text-sm">{error}</div>}
      {report && (
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold">Latest run result (Run {report.run_id})</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="p-3 bg-slate-50 rounded-lg"><div className="text-slate-500">Dataset</div><div className="font-semibold">{report.dataset_size} questions</div></div>
            <div className="p-3 bg-slate-50 rounded-lg"><div className="text-slate-500">Chunks indexed</div><div className="font-semibold">{report.chunk_count}</div></div>
            <div className="p-3 bg-slate-50 rounded-lg"><div className="text-slate-500">Duration</div><div className="font-semibold">{report.duration_seconds}s</div></div>
          </div>
          <div>
            <h3 className="font-medium mb-2">Retrieval metrics</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50"><tr><th className="text-left px-3 py-2">Mode</th><th className="px-3 py-2">P@5</th><th className="px-3 py-2">Recall@5</th><th className="px-3 py-2">Hit@5</th><th className="px-3 py-2">MRR</th><th className="px-3 py-2">NDCG@5</th></tr></thead>
                <tbody>
                  {Object.entries(report.retrieval || {}).map(([mode, m]: any) => (
                    <tr key={mode} className="border-t border-slate-100">
                      <td className="px-3 py-2 font-medium">{mode}</td>
                      <td className="px-3 py-2 text-center">{m['precision@5']}</td>
                      <td className="px-3 py-2 text-center">{m['recall@5']}</td>
                      <td className="px-3 py-2 text-center">{m['hit_rate@5']}</td>
                      <td className="px-3 py-2 text-center">{m.mrr}</td>
                      <td className="px-3 py-2 text-center">{m['ndcg@5']}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 className="font-medium mb-2">Generation metrics</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
              {Object.entries(report.generation || {}).map(([k,v]: any) => (
                <div key={k} className="p-3 bg-slate-50 rounded-lg"><div className="text-slate-500 text-xs">{k}</div><div className="font-semibold">{String(v)}</div></div>
              ))}
            </div>
          </div>
          <div className="text-xs text-slate-500">
            <div>Report JSON: {report.run_id ? `evaluation/reports/eval_run_${report.run_id}.json` : ''}</div>
            <div>Notes: faithfulness is a deterministic lexical claim-support proxy; answer correctness uses expected-keyword containment.</div>
          </div>
        </div>
      )}

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200"><h2 className="font-semibold">Evaluation history</h2></div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-600"><tr><th className="text-left px-4 py-3">ID</th><th className="text-left px-4 py-3">Status</th><th className="text-left px-4 py-3">Created</th><th className="text-left px-4 py-3">Faithfulness</th><th className="text-left px-4 py-3">Correctness</th><th className="text-left px-4 py-3">Report</th></tr></thead>
            <tbody>
              {isLoading && <tr><td className="px-4 py-4" colSpan={6}>Loading...</td></tr>}
              {(runs||[]).length === 0 && !isLoading && <tr><td className="px-4 py-6 text-slate-500" colSpan={6}>No evaluation runs yet.</td></tr>}
              {(runs||[]).map((r: any) => (
                <tr key={r.id} className="border-t border-slate-100">
                  <td className="px-4 py-3">{r.id}</td>
                  <td className="px-4 py-3"><span className={`text-xs px-2 py-1 rounded-full ${r.status==='completed'?'bg-green-100 text-green-700':r.status==='failed'?'bg-red-100 text-red-700':'bg-amber-100 text-amber-700'}`}>{r.status}</span></td>
                  <td className="px-4 py-3 text-slate-600">{r.created_at ? new Date(r.created_at).toLocaleString() : ''}</td>
                  <td className="px-4 py-3">{r.metrics?.generation?.faithfulness_mean ?? '-'}</td>
                  <td className="px-4 py-3">{r.metrics?.generation?.answer_correctness_mean ?? '-'}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{r.report_path || r.error || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
