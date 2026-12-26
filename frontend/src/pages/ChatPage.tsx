
import { useEffect, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../services/api';
import { Send, Plus, Trash2, MessageSquare, ChevronDown, ChevronRight } from 'lucide-react';
import type { Message, Conversation, Citation } from '../types';

function CitationCard({ c }: { c: Citation }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border border-slate-200 rounded-lg bg-slate-50">
      <button onClick={()=>setOpen(!open)} className="w-full flex items-center gap-2 px-3 py-2 text-left text-xs">
        {open ? <ChevronDown size={14}/> : <ChevronRight size={14}/>}
        <span className="font-medium text-brand-700">[{c.source_id}]</span>
        <span className="text-slate-700 truncate">{c.filename || c.source_uri || 'Source'}</span>
        {c.page_number ? <span className="text-slate-500">p.{c.page_number}</span> : null}
      </button>
      {open && <div className="px-3 pb-3 text-xs text-slate-600 whitespace-pre-wrap">
        {c.section && <div className="mb-1"><span className="font-medium">Section:</span> {c.section}</div>}
        {c.source_uri && <div className="mb-1 break-all"><span className="font-medium">URL:</span> {c.source_uri}</div>}
        <div className="mt-1">{c.excerpt}</div>
      </div>}
    </div>
  );
}

export default function ChatPage() {
  const qc = useQueryClient();
  const { data: sessions } = useQuery({ queryKey: ['sessions'], queryFn: api.listSessions });
  const [activeId, setActiveId] = useState<number | null>(null);
  const { data: messages, refetch: refetchMessages } = useQuery({ queryKey: ['messages', activeId], queryFn: () => api.getMessages(activeId!), enabled: !!activeId });
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, sending]);

  const newChat = async () => {
    const s = await api.createSession();
    qc.invalidateQueries({ queryKey: ['sessions'] });
    setActiveId(s.id);
  };

  const delSession = async (id: number) => {
    await api.deleteSession(id);
    qc.invalidateQueries({ queryKey: ['sessions'] });
    if (activeId === id) setActiveId(null);
  };

  const send = async () => {
    const q = input.trim();
    if (!q || sending) return;
    setSending(true); setError(''); setInput('');
    try {
      const res = await api.ask({ question: q, conversation_id: activeId, use_hybrid: true, use_reranker: true, use_query_rewrite: true });
      if (!activeId) setActiveId(res.conversation_id);
      await qc.invalidateQueries({ queryKey: ['sessions'] });
      await refetchMessages();
      // also refetch by new id
      if (!activeId) {
        setTimeout(() => { qc.invalidateQueries({ queryKey: ['messages', res.conversation_id] }); }, 200);
      }
    } catch (e: any) {
      setError(e.message || 'Failed to get answer');
      setInput(q);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Chat</h1>
          <p className="text-slate-500">Ask grounded questions over your ingested documents.</p>
        </div>
        <button className="btn-primary" onClick={newChat}><Plus size={16}/> New chat</button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[300px_1fr] gap-6 min-h-[70vh]">
        <div className="card p-3 space-y-2 overflow-auto">
          <div className="text-xs font-medium text-slate-500 px-2 mb-2">Conversations</div>
          {(sessions || []).length === 0 && <div className="text-sm text-slate-500 px-2">No conversations yet.</div>}
          {(sessions || []).map((s: Conversation) => (
            <div key={s.id} className={`group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer ${activeId===s.id ? 'bg-brand-50 border border-brand-200' : 'hover:bg-slate-50'}`} onClick={()=>setActiveId(s.id)}>
              <MessageSquare size={15} className="text-slate-400 shrink-0"/>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium truncate">{s.title || 'Chat'}</div>
                <div className="text-xs text-slate-500">{new Date(s.updated_at).toLocaleString()}</div>
              </div>
              <button className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-red-600" onClick={(e)=>{e.stopPropagation(); delSession(s.id);}}><Trash2 size={14}/></button>
            </div>
          ))}
        </div>

        <div className="card flex flex-col min-h-[70vh]">
          <div className="flex-1 overflow-auto p-5 space-y-4">
            {!activeId && <div className="h-full flex items-center justify-center text-slate-500 text-sm">Start a new chat or select a conversation.</div>}
            {activeId && (messages || []).map((m: Message) => (
              <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] rounded-2xl px-4 py-3 ${m.role === 'user' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-900'}`}>
                  <div className="whitespace-pre-wrap text-sm">{m.content}</div>
                  {m.role === 'assistant' && m.citations && m.citations.length > 0 && (
                    <div className="mt-3 space-y-2">
                      <div className="text-xs font-medium text-slate-600">Sources</div>
                      {m.citations.map((c: any, i: number) => <CitationCard key={i} c={c} />)}
                    </div>
                  )}
                  {m.role === 'assistant' && typeof m.confidence === 'number' && (
                    <div className="mt-2 text-xs text-slate-500">Confidence: {m.confidence}</div>
                  )}
                </div>
              </div>
            ))}
            {sending && <div className="flex justify-start"><div className="bg-slate-100 rounded-2xl px-4 py-3 text-sm text-slate-500">Searching documents and generating a grounded answer...</div></div>}
            {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">{error}</div>}
            <div ref={bottomRef} />
          </div>
          <div className="border-t border-slate-200 p-4">
            <div className="flex gap-3">
              <textarea className="input min-h-[52px] max-h-40" placeholder="Ask a question about your documents..." value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>{ if(e.key==='Enter' && !e.shiftKey){ e.preventDefault(); send(); } }} />
              <button className="btn-primary self-end" onClick={send} disabled={sending || !input.trim()}><Send size={16}/> Send</button>
            </div>
            <div className="text-xs text-slate-500 mt-2">Answers are grounded in retrieved documents. If evidence is insufficient, the assistant will say so.</div>
          </div>
        </div>
      </div>
    </div>
  );
}
