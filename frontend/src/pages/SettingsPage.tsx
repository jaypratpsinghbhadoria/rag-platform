import { useEffect, useState } from 'react';
import { api } from '../services/api';
import { Save } from 'lucide-react';

export default function SettingsPage() {
  const [cfg, setCfg] = useState<any>(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => { api.getRagConfig().then(setCfg).catch(e=>setErr(e.message)); }, []);
  if (!cfg) return <div className="text-sm text-slate-500">Loading settings…</div>;

  const set = (k: string, v: any) => setCfg((c: any) => ({ ...c, [k]: v }));
  const save = async () => {
    setSaving(true); setMsg(''); setErr('');
    try {
      const payload = {
        ...cfg,
        chunk_size: Number(cfg.chunk_size),
        chunk_overlap: Number(cfg.chunk_overlap),
        retrieval_top_k: Number(cfg.retrieval_top_k),
        rerank_top_n: Number(cfg.rerank_top_n),
        context_token_budget: Number(cfg.context_token_budget),
        similarity_threshold: Number(cfg.similarity_threshold),
        semantic_weight: Number(cfg.semantic_weight),
        keyword_weight: Number(cfg.keyword_weight),
        reranker_enabled: Boolean(cfg.reranker_enabled),
      };
      const saved = await api.updateRagConfig(payload);
      setCfg(saved); setMsg('Settings saved.');
    } catch (e: any) { setErr(e.message); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-slate-500 mt-1">Configure ingestion, retrieval, reranking, and generation for this workspace.</p>
      </div>
      {msg && <div className="p-3 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-xl bg-red-50 text-red-700 border border-red-200 text-sm">{err}</div>}

      <div className="card p-6 space-y-4">
        <div>
          <h2 className="font-semibold">Models</h2>
          <p className="text-sm text-slate-500 mt-0.5">Choose embedding and generation providers.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div><label className="label">Embedding provider</label><select className="input" value={cfg.embedding_provider} onChange={e=>set('embedding_provider', e.target.value)}><option value="local_hash">Local hash (offline)</option><option value="sentence_transformers">Sentence Transformers</option><option value="openai_compatible">OpenAI-compatible</option></select></div>
          <div><label className="label">Embedding model</label><input className="input" value={cfg.embedding_model} onChange={e=>set('embedding_model', e.target.value)} /></div>
          <div><label className="label">LLM provider</label><select className="input" value={cfg.llm_provider} onChange={e=>set('llm_provider', e.target.value)}><option value="groq">Groq</option><option value="ollama">Ollama (local)</option><option value="openai_compatible">OpenAI-compatible</option><option value="huggingface">HuggingFace</option><option value="local_extract">Local extractive (no key)</option></select></div>
          <div><label className="label">LLM model</label><input className="input" value={cfg.llm_model} onChange={e=>set('llm_model', e.target.value)} placeholder="e.g. openai/gpt-oss-20b" /></div>
        </div>
      </div>

      <div className="card p-6 space-y-4">
        <div>
          <h2 className="font-semibold">Chunking</h2>
          <p className="text-sm text-slate-500 mt-0.5">Control how documents are split for retrieval.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div><label className="label">Strategy</label><select className="input" value={cfg.chunking_strategy} onChange={e=>set('chunking_strategy', e.target.value)}><option value="recursive">Recursive</option><option value="structure_aware">Structure-aware</option><option value="fixed">Fixed</option><option value="sentence">Sentence</option><option value="token">Token</option><option value="semantic">Semantic</option><option value="parent_child">Parent-child</option></select></div>
          <div><label className="label">Chunk size</label><input className="input" type="number" min={100} value={cfg.chunk_size} onChange={e=>set('chunk_size', e.target.value)} /></div>
          <div><label className="label">Chunk overlap</label><input className="input" type="number" min={0} value={cfg.chunk_overlap} onChange={e=>set('chunk_overlap', e.target.value)} /></div>
        </div>
      </div>

      <div className="card p-6 space-y-4">
        <div>
          <h2 className="font-semibold">Retrieval & reranking</h2>
          <p className="text-sm text-slate-500 mt-0.5">Tune how evidence is selected before generation.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div><label className="label">Retrieval top K</label><input className="input" type="number" min={1} value={cfg.retrieval_top_k} onChange={e=>set('retrieval_top_k', e.target.value)} /></div>
          <div><label className="label">Rerank top N</label><input className="input" type="number" min={1} value={cfg.rerank_top_n} onChange={e=>set('rerank_top_n', e.target.value)} /></div>
          <div><label className="label">Context token budget</label><input className="input" type="number" min={256} value={cfg.context_token_budget} onChange={e=>set('context_token_budget', e.target.value)} /></div>
          <div><label className="label">Semantic weight</label><input className="input" type="number" step="0.1" min={0} max={1} value={cfg.semantic_weight} onChange={e=>set('semantic_weight', e.target.value)} /></div>
          <div><label className="label">Keyword weight</label><input className="input" type="number" step="0.1" min={0} max={1} value={cfg.keyword_weight} onChange={e=>set('keyword_weight', e.target.value)} /></div>
          <div><label className="label">Similarity threshold</label><input className="input" type="number" step="0.05" min={0} max={1} value={cfg.similarity_threshold} onChange={e=>set('similarity_threshold', e.target.value)} /></div>
          <div><label className="label">Reranker</label><select className="input" value={cfg.reranker_provider} onChange={e=>set('reranker_provider', e.target.value)}><option value="local_heuristic">Local heuristic</option><option value="cross_encoder">Cross-encoder</option></select></div>
          <div className="md:col-span-2"><label className="label">Reranker model</label><input className="input" value={cfg.reranker_model} onChange={e=>set('reranker_model', e.target.value)} /></div>
          <label className="flex items-center gap-2 text-sm text-slate-700"><input type="checkbox" checked={!!cfg.reranker_enabled} onChange={e=>set('reranker_enabled', e.target.checked)} /> Enable reranking</label>
        </div>
      </div>

      <div className="flex justify-end">
        <button className="btn-primary" onClick={save} disabled={saving}><Save size={16}/> {saving ? 'Saving…' : 'Save changes'}</button>
      </div>
    </div>
  );
}
