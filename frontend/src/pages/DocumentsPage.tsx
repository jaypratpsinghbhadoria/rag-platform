
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Upload, Link as LinkIcon, Trash2, RefreshCw, FileText } from 'lucide-react';

export default function DocumentsPage() {
  const qc = useQueryClient();
  const { data: docs, isLoading } = useQuery({ queryKey: ['documents'], queryFn: api.listDocuments, refetchInterval: 4000 });
  const [url, setUrl] = useState('');
  const [crawl, setCrawl] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const upload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setBusy(true); setErr(''); setMsg('');
    try {
      await api.uploadDocuments(Array.from(files));
      setMsg('Upload started. Processing will continue in background.');
      qc.invalidateQueries({ queryKey: ['documents'] });
    } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const ingestUrl = async () => {
    if (!url) return;
    setBusy(true); setErr(''); setMsg('');
    try {
      await api.ingestUrl(url, crawl);
      setMsg('URL ingestion started.');
      setUrl('');
      qc.invalidateQueries({ queryKey: ['documents'] });
    } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const del = async (id: number) => { if (!confirm('Delete this document and its indexed chunks?')) return; await api.deleteDocument(id); qc.invalidateQueries({ queryKey: ['documents'] }); };
  const reindex = async (id: number) => { await api.reindexDocument(id); qc.invalidateQueries({ queryKey: ['documents'] }); };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Documents</h1>
        <p className="text-slate-500">Upload files or ingest URLs. Supported: PDF, DOCX, TXT/MD, CSV/XLSX, PPTX, HTML/XML/JSON, images, ZIP, and more.</p>
      </div>

      {msg && <div className="p-3 rounded-lg bg-green-50 text-green-700 border border-green-200 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 border border-red-200 text-sm">{err}</div>}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold flex items-center gap-2"><Upload size={18}/> Upload files</h2>
          <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center bg-slate-50">
            <input type="file" multiple onChange={e => upload(e.target.files)} className="block w-full text-sm" />
            <p className="text-xs text-slate-500 mt-2">Drag/drop supported by browser file picker. Multiple files allowed.</p>
          </div>
          {busy && <div className="text-sm text-slate-500">Working...</div>}
        </div>
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold flex items-center gap-2"><LinkIcon size={18}/> Ingest URL</h2>
          <label className="label">Public URL</label>
          <input className="input" placeholder="https://example.com/article" value={url} onChange={e=>setUrl(e.target.value)} />
          <label className="flex items-center gap-2 text-sm text-slate-700"><input type="checkbox" checked={crawl} onChange={e=>setCrawl(e.target.checked)} /> Crawl same-domain links (limited)</label>
          <button className="btn-primary" onClick={ingestUrl} disabled={busy || !url}>Ingest URL</button>
          <p className="text-xs text-slate-500">Public http(s) URLs only. Private/local addresses are blocked.</p>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="font-semibold">Ingested documents</h2>
          <button className="btn-secondary" onClick={()=>qc.invalidateQueries({queryKey:['documents']})}><RefreshCw size={16}/> Refresh</button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="text-left px-4 py-3">File</th>
                <th className="text-left px-4 py-3">Type</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Size</th>
                <th className="text-left px-4 py-3">Meta</th>
                <th className="text-left px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {isLoading && <tr><td className="px-4 py-4" colSpan={6}>Loading...</td></tr>}
              {(docs||[]).length === 0 && !isLoading && <tr><td className="px-4 py-6 text-slate-500" colSpan={6}>No documents yet.</td></tr>}
              {(docs||[]).map((d: any) => (
                <tr key={d.id} className="border-t border-slate-100 align-top">
                  <td className="px-4 py-3">
                    <div className="font-medium flex items-center gap-2"><FileText size={15} className="text-slate-400"/> {d.filename}</div>
                    <div className="text-xs text-slate-500">{d.title || d.source_uri || ''}</div>
                    {d.error_message && <div className="text-xs text-red-600 mt-1">{d.error_message}</div>}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{d.source_type}</td>
                  <td className="px-4 py-3"><span className={`text-xs px-2 py-1 rounded-full ${d.status==='indexed'?'bg-green-100 text-green-700': d.status==='failed'?'bg-red-100 text-red-700':'bg-amber-100 text-amber-700'}`}>{d.status}</span></td>
                  <td className="px-4 py-3 text-slate-600">{d.file_size ? `${Math.round(d.file_size/1024)} KB` : '-'}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{d.language ? `lang:${d.language} ` : ''}{d.page_count ? `pages:${d.page_count} ` : ''}{d.word_count ? `words:${d.word_count}` : ''}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button className="btn-secondary px-2 py-1" onClick={()=>reindex(d.id)} title="Reindex"><RefreshCw size={14}/></button>
                      <button className="btn-secondary px-2 py-1 text-red-600" onClick={()=>del(d.id)} title="Delete"><Trash2 size={14}/></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
