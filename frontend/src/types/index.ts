
export interface User { id: number; email: string; full_name: string; role: string }
export interface DocumentItem {
  id: number; workspace_id: number; filename: string; source_type: string; source_uri: string;
  content_type: string; file_size: number; status: string; error_message: string; title: string;
  language: string; page_count: number; word_count: number; meta: any; created_at: string; updated_at: string;
}
export interface Citation { source_id: string; document_id?: number; filename: string; page_number?: number; section?: string; source_uri?: string; chunk_id?: number; excerpt: string; score?: number }
export interface ChatResponse { conversation_id: number; answer: string; citations: Citation[]; confidence?: number; grounded: boolean; insufficient_context: boolean; verification: any; retrieval: any; trace_id: string }
export interface Conversation { id: number; title: string; created_at: string; updated_at: string }
export interface Message { id: number; role: 'user'|'assistant'; content: string; citations: any[]; confidence?: number; created_at: string }
