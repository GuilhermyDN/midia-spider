import React, { useState, useEffect, useCallback } from 'react';

const PLATFORM_META = {
  instagram: { icon: '📸', label: 'Instagram', color: '#e1306c' },
  facebook:  { icon: '👤', label: 'Facebook',  color: '#1877f2' },
  linkedin:  { icon: '💼', label: 'LinkedIn',  color: '#0a66c2' },
};

const STATUS_META = {
  queued:         { label: '⏳ Na fila',     color: '#fbbf24' },
  publishing:     { label: '🔄 Publicando',  color: '#60a5fa' },
  published:      { label: '✅ Publicado',   color: '#34d399' },
  failed:         { label: '❌ Falhou',      color: '#f87171' },
  pending_config: { label: '⚙️ Config. pendente', color: '#a78bfa' },
};

function JobRow({ job, onRetry }) {
  const pm = PLATFORM_META[job.platform] || { icon: '🌐', label: job.platform, color: '#888' };
  const sm = STATUS_META[job.status]     || { label: job.status, color: '#888' };

  return (
    <div style={s.row}>
      <div style={{ ...s.platformBadge, background: pm.color + '18', border: `1px solid ${pm.color}44` }}>
        <span>{pm.icon}</span>
        <span style={{ color: pm.color, fontWeight: 700, fontSize: 12 }}>{pm.label}</span>
      </div>

      <div style={s.jobInfo}>
        <div style={s.jobTitle}>Post #{job.post_id}</div>
        <div style={s.jobDate}>{new Date(job.created_at).toLocaleString('pt-BR')}</div>
        {job.error_msg && (
          <div style={s.errorMsg}>{job.error_msg}</div>
        )}
      </div>

      <div style={{ ...s.statusBadge, color: sm.color, background: sm.color + '15', border: `1px solid ${sm.color}30` }}>
        {sm.label}
      </div>

      {(job.status === 'failed' || job.status === 'pending_config') && (
        <button style={s.retryBtn} onClick={() => onRetry(job.id)}>
          ↩ Retentar
        </button>
      )}
    </div>
  );
}

export default function QueuePanel({ token }) {
  const [jobs, setJobs] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState(null);

  const showToast = (msg, ok = true) => {
    setToast({ msg, ok });
    setTimeout(() => setToast(null), 3000);
  };

  const fetchJobs = useCallback(async () => {
    try {
      const url = filter === 'all'
        ? `${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/queue?limit=100`
        : `${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/queue?status=${filter}&limit=100`;
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      if (res.ok) setJobs(await res.json());
    } finally {
      setLoading(false);
    }
  }, [token, filter]);

  useEffect(() => { fetchJobs(); }, [fetchJobs]);

  const handleRetry = async (jobId) => {
    try {
      const res = await fetch(`${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/queue/${jobId}/retry`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        showToast('Retentativa iniciada!');
        setTimeout(fetchJobs, 1500);
      }
    } catch {
      showToast('Erro ao retentar', false);
    }
  };

  const filters = ['all', 'queued', 'published', 'failed', 'pending_config'];
  const filterLabels = { all: 'Todos', queued: '⏳ Fila', published: '✅ Publicados', failed: '❌ Falhas', pending_config: '⚙️ Config' };

  const counts = {};
  jobs.forEach(j => { counts[j.status] = (counts[j.status] || 0) + 1; });

  return (
    <div style={s.root}>
      {toast && (
        <div style={{ ...s.toast, background: toast.ok ? '#10b981' : '#ef4444' }}>{toast.msg}</div>
      )}

      {/* Config reminder */}
      {(counts['pending_config'] || 0) > 0 && (
        <div style={s.configAlert}>
          <span>⚙️</span>
          <div>
            <div style={{ fontWeight: 700, fontSize: 13 }}>Tokens de API não configurados</div>
            <div style={{ fontSize: 12, color: '#888', marginTop: 2 }}>
              Adicione as variáveis no <code style={{ color: '#a78bfa' }}>.env</code> para publicar automaticamente:
              INSTAGRAM_ACCESS_TOKEN, FACEBOOK_PAGE_ACCESS_TOKEN, LINKEDIN_ACCESS_TOKEN
            </div>
          </div>
        </div>
      )}

      {/* Filtros */}
      <div style={s.filters}>
        {filters.map(f => (
          <button
            key={f}
            style={{ ...s.filterBtn, ...(filter === f ? s.filterBtnActive : {}) }}
            onClick={() => setFilter(f)}
          >
            {filterLabels[f]}
            {f !== 'all' && counts[f] ? <span style={s.filterCount}>{counts[f]}</span> : null}
          </button>
        ))}
        <button style={s.refreshBtn} onClick={fetchJobs}>🔄</button>
      </div>

      {/* Lista */}
      {loading ? (
        <div style={s.empty}>Carregando...</div>
      ) : jobs.length === 0 ? (
        <div style={s.empty}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>📭</div>
          <div>Nenhuma publicação aqui.</div>
          <div style={{ color: '#444', fontSize: 13, marginTop: 8 }}>
            Aprove um post para ele aparecer na fila.
          </div>
        </div>
      ) : (
        <div style={s.list}>
          {jobs.map(job => (
            <JobRow key={job.id} job={job} onRetry={handleRetry} />
          ))}
        </div>
      )}
    </div>
  );
}

const s = {
  root: { display: 'flex', flexDirection: 'column', gap: 16 },
  toast: {
    position: 'fixed', top: 20, right: 20, zIndex: 200,
    padding: '12px 20px', borderRadius: 10, color: '#fff',
    fontWeight: 600, fontSize: 14,
  },
  configAlert: {
    background: 'rgba(167,139,250,0.08)', border: '1px solid rgba(167,139,250,0.25)',
    borderRadius: 12, padding: '14px 18px', display: 'flex', gap: 14, alignItems: 'flex-start',
    fontSize: 13, color: '#c4b5fd',
  },
  filters: { display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' },
  filterBtn: {
    background: '#1a1a1a', border: '1px solid #2a2a2a', borderRadius: 20,
    color: '#666', padding: '7px 14px', cursor: 'pointer', fontSize: 12,
    fontWeight: 600, display: 'flex', gap: 6, alignItems: 'center',
  },
  filterBtnActive: { background: '#1e1e2e', border: '1px solid #4c4c7a', color: '#a78bfa' },
  filterCount: {
    background: '#2a2a3e', color: '#a78bfa', borderRadius: 10,
    padding: '0px 6px', fontSize: 10, fontWeight: 700,
  },
  refreshBtn: {
    background: '#1a1a1a', border: '1px solid #2a2a2a', borderRadius: 20,
    color: '#555', padding: '7px 12px', cursor: 'pointer', fontSize: 12, marginLeft: 'auto',
  },
  list: { display: 'flex', flexDirection: 'column', gap: 10 },
  row: {
    background: '#1a1a1a', border: '1px solid #2a2a2a', borderRadius: 14,
    padding: '16px 18px', display: 'flex', alignItems: 'center', gap: 14,
    flexWrap: 'wrap',
  },
  platformBadge: {
    display: 'flex', alignItems: 'center', gap: 6, padding: '6px 12px',
    borderRadius: 20, flexShrink: 0, minWidth: 100,
  },
  jobInfo: { flex: 1, minWidth: 120 },
  jobTitle: { fontWeight: 700, fontSize: 13, color: '#e0e0e0' },
  jobDate: { fontSize: 11, color: '#555', marginTop: 2 },
  errorMsg: {
    background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.2)',
    borderRadius: 6, padding: '4px 8px', fontSize: 11, color: '#f87171', marginTop: 6,
  },
  statusBadge: {
    padding: '5px 12px', borderRadius: 20, fontSize: 11,
    fontWeight: 700, flexShrink: 0, whiteSpace: 'nowrap',
  },
  retryBtn: {
    background: '#1e1e2e', border: '1px solid #3a3a5e', borderRadius: 8,
    color: '#a78bfa', padding: '6px 12px', cursor: 'pointer', fontSize: 12,
    fontWeight: 600, flexShrink: 0,
  },
  empty: { textAlign: 'center', color: '#444', marginTop: 60, fontSize: 15 },
};
