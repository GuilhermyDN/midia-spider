import React, { useState } from 'react';

export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError]   = useState('');
  const [shake, setShake]   = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true); setError('');
    try {
      const res = await fetch(`${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (res.ok) {
        onLogin(data.token, data.username);
      } else {
        setError(data.detail || 'Usuário ou senha incorretos');
        setShake(true);
        setTimeout(() => setShake(false), 600);
      }
    } catch {
      setError('Servidor não encontrado. Backend está rodando?');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={s.root}>
      {/* Blobs de fundo */}
      <div style={{ ...s.blob, background: '#8b5cf644', top: '10%', left: '10%', width: 500, height: 500 }} />
      <div style={{ ...s.blob, background: '#ec489944', bottom: '10%', right: '10%', width: 400, height: 400 }} />

      <div style={{ ...s.card, animation: shake ? 'shake 0.5s' : 'fadeIn 0.4s' }}>
        {/* Logo */}
        <div style={s.logo}>
          <span style={s.logoIcon}>🕷️</span>
          <div style={s.logoText}>Mídia Spider</div>
          <div style={s.logoSub}>Content Automation</div>
        </div>

        <form onSubmit={handleSubmit} style={s.form}>
          <div style={s.field}>
            <label style={s.label}>Usuário</label>
            <input
              style={s.input}
              type="text"
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="seu usuário"
              autoComplete="username"
              required
            />
          </div>

          <div style={s.field}>
            <label style={s.label}>Senha</label>
            <input
              style={s.input}
              type="password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="••••••••••"
              autoComplete="current-password"
              required
            />
          </div>

          {error && <div style={s.error}>{error}</div>}

          <button style={{ ...s.btn, opacity: loading ? 0.7 : 1 }} type="submit" disabled={loading}>
            {loading ? '⏳ Entrando...' : 'Entrar →'}
          </button>
        </form>

        <div style={s.footer}>Tech • IA • Dev</div>
      </div>

      <style>{`
        @keyframes fadeIn { from { opacity:0; transform:translateY(20px) } to { opacity:1; transform:translateY(0) } }
        @keyframes shake  {
          0%,100% { transform:translateX(0) }
          20%,60% { transform:translateX(-10px) }
          40%,80% { transform:translateX(10px) }
        }
        @keyframes blobPulse { 0%,100%{transform:scale(1)} 50%{transform:scale(1.08)} }
      `}</style>
    </div>
  );
}

const s = {
  root: {
    minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
    background: '#04020f', position: 'relative', overflow: 'hidden',
  },
  blob: {
    position: 'absolute', borderRadius: '50%', filter: 'blur(90px)',
    animation: 'blobPulse 6s ease-in-out infinite', pointerEvents: 'none',
  },
  card: {
    background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)',
    borderRadius: 24, padding: '48px 44px', width: 400, position: 'relative', zIndex: 1,
    backdropFilter: 'blur(20px)',
  },
  logo: { textAlign: 'center', marginBottom: 36 },
  logoIcon: { fontSize: 48, display: 'block', marginBottom: 8 },
  logoText: { fontSize: 26, fontWeight: 800, color: '#f0f0f0', letterSpacing: -0.5 },
  logoSub: { fontSize: 12, color: '#8b5cf6', marginTop: 4, letterSpacing: 2, textTransform: 'uppercase' },
  form: { display: 'flex', flexDirection: 'column', gap: 20 },
  field: { display: 'flex', flexDirection: 'column', gap: 8 },
  label: { fontSize: 12, fontWeight: 600, color: '#888', textTransform: 'uppercase', letterSpacing: 1 },
  input: {
    background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.10)',
    borderRadius: 10, color: '#f0f0f0', fontSize: 15, padding: '12px 16px',
    outline: 'none', transition: 'border-color .2s',
  },
  error: {
    background: 'rgba(239,68,68,0.12)', border: '1px solid rgba(239,68,68,0.3)',
    borderRadius: 8, color: '#f87171', fontSize: 13, padding: '10px 14px', textAlign: 'center',
  },
  btn: {
    background: 'linear-gradient(135deg,#8b5cf6,#ec4899)', color: '#fff',
    border: 'none', borderRadius: 12, padding: '14px', fontSize: 15, fontWeight: 700,
    cursor: 'pointer', marginTop: 4, transition: 'opacity .2s',
    boxShadow: '0 8px 32px rgba(139,92,246,0.35)',
  },
  footer: { textAlign: 'center', color: '#333', fontSize: 11, marginTop: 32, letterSpacing: 2 },
};
