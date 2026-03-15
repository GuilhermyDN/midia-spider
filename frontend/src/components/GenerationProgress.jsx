import React, { useEffect, useRef, useState } from 'react';

const KIND_STYLES = {
  step:    { color: '#a78bfa', icon: '⚡' },
  success: { color: '#34d399', icon: '✅' },
  error:   { color: '#f87171', icon: '❌' },
  warning: { color: '#fbbf24', icon: '⚠️' },
  info:    { color: '#94a3b8', icon: '   ' },
};

function LogLine({ entry, animate }) {
  const ks = KIND_STYLES[entry.kind] || KIND_STYLES.info;
  return (
    <div style={{
      ...s.logLine,
      animation: animate ? 'slideIn 0.25s ease' : 'none',
      color: ks.color,
    }}>
      <span style={s.logTs}>{entry.ts}</span>
      <span style={s.logIcon}>{ks.icon}</span>
      <span style={s.logMsg}>{entry.message}</span>
    </div>
  );
}

export default function GenerationProgress({ token, onClose, onDone }) {
  const [state, setState] = useState({ running: true, pct: 0, logs: [], done: false, error: false });
  const [visibleCount, setVisibleCount] = useState(0);
  const logRef = useRef(null);
  const intervalRef = useRef(null);

  useEffect(() => {
    const poll = async () => {
      try {
        const res = await fetch(`${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/generate/status`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) return;
        const data = await res.json();
        setState(data);
        setVisibleCount(data.logs.length);
        if (data.done) {
          clearInterval(intervalRef.current);
          if (!data.error && onDone) setTimeout(onDone, 2000);
        }
      } catch { /* silencio */ }
    };

    poll();
    intervalRef.current = setInterval(poll, 800);
    return () => clearInterval(intervalRef.current);
  }, [token]);

  // Auto-scroll
  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [visibleCount]);

  const pct = state.pct || 0;

  return (
    <div style={s.overlay}>
      <div style={s.modal}>
        {/* Header */}
        <div style={s.header}>
          <div style={s.headerLeft}>
            <span style={{ fontSize: 20 }}>{state.done ? (state.error ? '❌' : '✅') : '⚡'}</span>
            <div>
              <div style={s.title}>
                {state.done
                  ? (state.error ? 'Geração falhou' : 'Posts gerados!')
                  : 'Gerando posts...'}
              </div>
              <div style={s.subtitle}>
                {state.done
                  ? (state.error ? 'Verifique os logs abaixo' : 'Acesse a aba "Para Aprovar"')
                  : `Passo ${state.step || 0} de ${state.total_steps || 8}`}
              </div>
            </div>
          </div>
          {state.done && (
            <button style={s.closeBtn} onClick={onClose}>✕</button>
          )}
        </div>

        {/* Barra de progresso */}
        <div style={s.barTrack}>
          <div style={{
            ...s.barFill,
            width: `${pct}%`,
            background: state.error
              ? 'linear-gradient(90deg,#ef4444,#f87171)'
              : 'linear-gradient(90deg,#8b5cf6,#ec4899)',
            transition: 'width 0.6s ease',
          }} />
          <div style={s.barPct}>{pct}%</div>
        </div>

        {/* Steps indicadores */}
        <div style={s.steps}>
          {[
            'Feeds RSS', 'Ranking', 'Post 1', 'Post 2',
            'Imagem 1', 'Imagem 2', 'Salvar', 'Pronto'
          ].map((label, i) => {
            const stepNum = i + 1;
            const done    = (state.step || 0) >= stepNum;
            const active  = (state.step || 0) === stepNum - 1 && state.running;
            return (
              <div key={i} style={s.stepItem}>
                <div style={{
                  ...s.stepDot,
                  background: done
                    ? (state.error && i === (state.step || 0) - 1 ? '#ef4444' : '#8b5cf6')
                    : active ? '#fbbf24' : '#222',
                  border: active ? '2px solid #fbbf24' : done ? '2px solid #8b5cf6' : '2px solid #333',
                  boxShadow: active ? '0 0 12px #fbbf2480' : done ? '0 0 8px #8b5cf640' : 'none',
                }}>
                  {done && !active ? '✓' : active ? '…' : stepNum}
                </div>
                <div style={{ ...s.stepLabel, color: done ? '#a78bfa' : active ? '#fbbf24' : '#444' }}>
                  {label}
                </div>
              </div>
            );
          })}
        </div>

        {/* Terminal de logs */}
        <div style={s.terminal}>
          <div style={s.termHeader}>
            <div style={s.termDot} /><div style={{ ...s.termDot, background: '#fbbf24' }} />
            <div style={{ ...s.termDot, background: '#34d399' }} />
            <span style={s.termTitle}>stdout</span>
          </div>
          <div style={s.termBody} ref={logRef}>
            {state.logs && state.logs.map((entry, i) => (
              <LogLine key={entry.id} entry={entry} animate={i === state.logs.length - 1} />
            ))}
            {state.running && (
              <div style={{ ...s.logLine, color: '#555' }}>
                <span style={s.logTs}>--:--:--</span>
                <span style={s.cursor}>▋</span>
              </div>
            )}
          </div>
        </div>

        {state.done && !state.error && (
          <button style={s.doneBtn} onClick={onClose}>
            Ver posts para aprovar →
          </button>
        )}
      </div>

      <style>{`
        @keyframes slideIn { from{opacity:0;transform:translateX(-8px)} to{opacity:1;transform:translateX(0)} }
        @keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
        .cursor { animation: blink 1s infinite; }
      `}</style>
    </div>
  );
}

const s = {
  overlay: {
    position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.85)',
    backdropFilter: 'blur(6px)', display: 'flex', alignItems: 'center',
    justifyContent: 'center', zIndex: 100, padding: 24,
  },
  modal: {
    background: '#0d0d14', border: '1px solid #1e1e2e', borderRadius: 20,
    width: '100%', maxWidth: 660, display: 'flex', flexDirection: 'column', gap: 20,
    padding: 28, boxShadow: '0 32px 80px rgba(0,0,0,.7)',
    animation: 'fadeUp 0.3s ease',
  },
  header: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' },
  headerLeft: { display: 'flex', alignItems: 'center', gap: 14 },
  title: { fontWeight: 800, fontSize: 18, color: '#f0f0f0' },
  subtitle: { fontSize: 12, color: '#555', marginTop: 2 },
  closeBtn: {
    background: '#1e1e2e', border: '1px solid #2a2a3e', borderRadius: 8,
    color: '#888', padding: '6px 12px', cursor: 'pointer', fontSize: 14,
  },
  barTrack: {
    background: '#111', borderRadius: 99, height: 10,
    position: 'relative', overflow: 'hidden',
  },
  barFill: { height: '100%', borderRadius: 99, minWidth: 4 },
  barPct: {
    position: 'absolute', right: 10, top: '50%', transform: 'translateY(-50%)',
    fontSize: 9, color: '#555', fontWeight: 700,
  },
  steps: {
    display: 'flex', gap: 6, justifyContent: 'space-between',
    padding: '4px 0',
  },
  stepItem: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, flex: 1 },
  stepDot: {
    width: 28, height: 28, borderRadius: '50%', display: 'flex',
    alignItems: 'center', justifyContent: 'center', fontSize: 10,
    fontWeight: 700, color: '#fff', transition: 'all 0.3s',
  },
  stepLabel: { fontSize: 9, fontWeight: 600, textAlign: 'center', transition: 'color 0.3s' },
  terminal: {
    background: '#060608', border: '1px solid #1a1a28',
    borderRadius: 12, overflow: 'hidden',
  },
  termHeader: {
    background: '#0f0f18', padding: '10px 14px', display: 'flex',
    alignItems: 'center', gap: 6, borderBottom: '1px solid #1a1a28',
  },
  termDot: { width: 10, height: 10, borderRadius: '50%', background: '#ef4444' },
  termTitle: { fontSize: 11, color: '#333', marginLeft: 6, fontFamily: 'monospace' },
  termBody: {
    padding: '14px 16px', fontFamily: 'monospace', fontSize: 12,
    maxHeight: 240, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 4,
  },
  logLine: { display: 'flex', alignItems: 'baseline', gap: 8, lineHeight: 1.6 },
  logTs: { color: '#2a2a3a', fontSize: 10, flexShrink: 0, width: 52 },
  logIcon: { fontSize: 11, flexShrink: 0, width: 20, textAlign: 'center' },
  logMsg: { flex: 1 },
  cursor: { animation: 'blink 1s infinite', color: '#8b5cf6', fontSize: 14 },
  doneBtn: {
    background: 'linear-gradient(135deg,#8b5cf6,#ec4899)', color: '#fff',
    border: 'none', borderRadius: 12, padding: '13px', fontSize: 14,
    fontWeight: 700, cursor: 'pointer', textAlign: 'center',
    boxShadow: '0 8px 24px rgba(139,92,246,0.4)',
  },
};
