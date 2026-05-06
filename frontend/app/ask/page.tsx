'use client';
import { useState } from 'react';
import { api } from '@/lib/api';
import ArtifactPanel from '@/components/ArtifactPanel';
import AuditTracePanel from '@/components/AuditTracePanel';
import AwarenessStatePanel from '@/components/AwarenessStatePanel';
import ConfidenceLedgerPanel from '@/components/ConfidenceLedgerPanel';
import RejectedClaimsPanel from '@/components/RejectedClaimsPanel';
import SourceAtomsPanel from '@/components/SourceAtomsPanel';
import VerifiedClaimsPanel from '@/components/VerifiedClaimsPanel';

export default function AskPage() {
  const [query, setQuery] = useState('What time is it in San Francisco?');
  const [mode, setMode] = useState('current_fact');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  async function submit() { setLoading(true); try { setResult(await api('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query, mode, selected_document_ids: [] }) })); } finally { setLoading(false); } }
  return <main className="mx-auto max-w-7xl p-6"><div className="grid gap-4 lg:grid-cols-3"><section className="panel"><p className="label">User Request</p><textarea className="mt-2 h-36 w-full rounded bg-slate-900 p-3" value={query} onChange={e => setQuery(e.target.value)} /><select className="mt-3 w-full rounded bg-slate-900 p-2" value={mode} onChange={e => setMode(e.target.value)}>{['personal_memory','legal','research','current_fact','factcheck'].map(m => <option key={m}>{m}</option>)}</select><button className="mt-3 rounded bg-sky-500 px-4 py-2 font-semibold text-slate-950" onClick={submit}>{loading ? 'Compiling…' : 'Ask / Compile Artifact'}</button><p className="mt-4 text-xs text-slate-400">Raw model output is saved only as candidate material in the audit trace; it is never rendered as the answer.</p></section><AwarenessStatePanel rt={result?.rt}/><ArtifactPanel artifact={result?.artifact}/></div><div className="mt-4 grid gap-4 lg:grid-cols-2"><SourceAtomsPanel atoms={result?.source_atoms || []}/><VerifiedClaimsPanel claims={result?.verified_claims || []}/><RejectedClaimsPanel claims={result?.rejected_claims || []}/><ConfidenceLedgerPanel ledger={result?.confidence_ledger}/></div><div className="mt-4"><AuditTracePanel trace={result?.audit_trace || []}/></div></main>;
}
