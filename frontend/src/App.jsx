import React, { useState, useEffect, useCallback } from 'react';
import PostCard from './components/PostCard';
import LoginPage from './components/LoginPage';
import GenerationProgress from './components/GenerationProgress';
import QueuePanel from './components/QueuePanel';
import ConnectionsPage from './components/ConnectionsPage';

// Em produção usa URL relativa (nginx faz proxy). Em dev aponta pro backend local.
const API = process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000';

const TABS = [
  { key: 'draft',       label: 'Para Aprovar', icon: '⏳' },
  { key: 'approved',    label: 'Aprovados',    icon: '✅' },
  { key: 'rejected',    label: 'Rejeitados',   icon: '❌' },
  { key: 'queue',       label: 'Publicações',  icon: '🚀' },
  { key: 'connections', label: 'Contas',       icon: '🔗' },
];

export default function App() {
  const [auth, setAuth]                 = useState({ token: null, username: null });
  const [posts, setPosts]               = useState([]);
  const [stats, setStats]               = useState({});
  const [activeTab, setTab]             = useState('draft');
  const [loading, setLoading]           = useState(true);
  const [toast, setToast]               = useState(null);
  const [showProgress, setShowProgress] = useState(false);
  const [sidebarOpen, setSidebarOpen]   = useState(false);
  const [isMobile, setIsMobile]         = useState(window.innerWidth < 768);

  useEffect(() => {
    const onResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3200);
  };

  const headers = useCallback(() => ({
    'Content-Type': 'application/json',
    Authorization: `Bearer ${auth.token}`,
  }), [auth.token]);

  const fetchPosts = useCallback(async () => {
    if (!auth.token || activeTab === 'queue' || activeTab === 'connections') return;
    setLoading(true);
    try {
      const [postsRes, statsRes] = await Promise.all([
        fetch(`${API}/posts?status=${activeTab}&limit=30`, { headers: headers() }),
        fetch(`${API}/stats`, { headers: headers() }),
      ]);
      if (postsRes.ok) setPosts(await postsRes.json());
      if (statsRes.ok) setStats(await statsRes.json());
    } catch {
      showToast('Servidor offline. Backend rodando?', 'error');
    } finally {
      setLoading(false);
    }
  }, [auth.token, activeTab, headers]);

  useEffect(() => { if (auth.token) fetchPosts(); }, [fetchPosts, auth.token]);

  const handleLogin  = (token, username) => setAuth({ token, username });
  const handleLogout = async () => {
    try { await fetch(`${API}/auth/logout`, { method: 'POST', headers: headers() }); } catch { /**/ }
    setAuth({ token: null, username: null });
  };

  const handleAction = async (id, action) => {
    try {
      const res = await fetch(`${API}/posts/${id}/${action}`, { method: 'POST', headers: headers() });
      if (res.ok) {
        if (action === 'approve') {
          showToast('✅ Post aprovado! Enviando para a fila...');
          setTimeout(() => setTab('queue'), 1200);
        } else {
          showToast('❌ Post rejeitado');
        }
        fetchPosts();
      }
    } catch { showToast('Erro', 'error'); }
  };

  const handleSave = async (id, data) => {
    try {
      const res = await fetch(`${API}/posts/${id}`, {
        method: 'PATCH', headers: headers(), body: JSON.stringify(data),
      });
      if (res.ok) { showToast('💾 Post salvo!'); fetchPosts(); }
    } catch { showToast('Erro ao salvar', 'error'); }
  };

  const handleGenerate = async () => {
    setSidebarOpen(false);
    try {
      const res  = await fetch(`${API}/generate/now`, { method: 'POST', headers: headers() });
      const data = await res.json();
      if (data.message?.includes('andamento')) showToast('Geração já em andamento!', 'warning');
      setShowProgress(true);
    } catch { showToast('Erro ao gerar', 'error'); }
  };

  const handleTabChange = (key) => { setTab(key); setSidebarOpen(false); };
  const onProgressDone  = () => { setShowProgress(false); setTab('draft'); fetchPosts(); };

  if (!auth.token) return <LoginPage onLogin={handleLogin} />;

  const queueStats = stats.queue || {};

  return (
    <div className="app-root">
      {toast && (
        <div style={{
          position: 'fixed', top: 20, right: 20, zIndex: 999, maxWidth: 'calc(100vw - 40px)',
          padding: '12px 20px', borderRadius: 10, color: '#fff', fontWeight: 600, fontSize: 14,
          boxShadow: '0 4px 24px rgba(0,0,0,.5)', animation: 'fadeIn .2s ease',
          background: toast.type === 'error' ? '#ef4444' : toast.type === 'warning' ? '#f59e0b' : '#10b981',
        }}>{toast.msg}</div>
      )}

      {showProgress && (
        <GenerationProgress
          token={auth.token}
          onClose={() => { setShowProgress(false); fetchPosts(); }}
          onDone={onProgressDone}
        />
      )}

      {sidebarOpen && isMobile && (
        <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />
      )}

      {/* ── Sidebar ── */}
      <aside className={`sidebar ${!isMobile || sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-top">
          <div className="logo">
            <span style={{ fontSize: 26 }}>🕷️</span>
            <div>
              <div className="logo-title">Mídia Spider</div>
              <div className="logo-sub">@{auth.username}</div>
            </div>
          </div>
          {isMobile && (
            <button className="icon-btn" onClick={() => setSidebarOpen(false)}>✕</button>
          )}
        </div>

        <nav className="nav">
          {TABS.map(tab => {
            const cnt = tab.key === 'queue'
              ? (queueStats.queued || 0) + (queueStats.failed || 0) + (queueStats.pending_config || 0)
              : stats[tab.key];
            return (
              <button
                key={tab.key}
                className={`nav-btn ${activeTab === tab.key ? 'nav-active' : ''}`}
                onClick={() => handleTabChange(tab.key)}
              >
                <span>{tab.icon} {tab.label}</span>
                {cnt > 0 && <span className="nav-count">{cnt}</span>}
              </button>
            );
          })}
        </nav>

        <div className="side-footer">
          <button className="gen-btn" onClick={handleGenerate}>⚡ Gerar agora</button>
          <div className="sched-info">Automático todo dia às 08:00</div>
          <button className="logout-btn" onClick={handleLogout}>Sair</button>
        </div>
      </aside>

      {/* ── Main ── */}
      <main className="main">
        <div className="topbar">
          <button className="icon-btn hamburger" onClick={() => setSidebarOpen(true)}>☰</button>
          <span className="topbar-title">🕷️ Mídia Spider</span>
          <button className="gen-btn-sm" onClick={handleGenerate}>⚡</button>
        </div>

        <div className="main-header">
          <h1 className="page-title">
            {TABS.find(t => t.key === activeTab)?.icon} {TABS.find(t => t.key === activeTab)?.label}
          </h1>
          {activeTab !== 'queue' && activeTab !== 'connections' && (
            <button className="refresh-btn" onClick={fetchPosts}>🔄</button>
          )}
        </div>

        <div className="main-content">
          {activeTab === 'connections' ? <ConnectionsPage token={auth.token} />
          : activeTab === 'queue'      ? <QueuePanel token={auth.token} />
          : loading ? <div className="empty">Carregando...</div>
          : posts.length === 0 ? (
            <div className="empty">
              <div style={{ fontSize: 44, marginBottom: 12 }}>📭</div>
              <div>Nenhum post aqui.</div>
              {activeTab === 'draft' && (
                <div style={{ color: '#444', fontSize: 13, marginTop: 8 }}>
                  Clique em "⚡ Gerar agora" para criar os posts de hoje.
                </div>
              )}
            </div>
          ) : (
            <div className="grid">
              {posts.map(post => (
                <PostCard key={post.id} post={post} onAction={handleAction} onSave={handleSave} />
              ))}
            </div>
          )}
        </div>
      </main>

      <style>{`
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: #0a0a0f; color: #f0f0f0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }

        .app-root { display: flex; min-height: 100vh; background: #0a0a0f; }

        .sidebar {
          width: 248px; flex-shrink: 0;
          background: #0d0d14; border-right: 1px solid #1a1a28;
          display: flex; flex-direction: column; padding: 20px 14px;
          position: sticky; top: 0; height: 100vh; z-index: 100;
        }
        .sidebar-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 28px; }
        .logo { display: flex; align-items: center; gap: 10px; }
        .logo-title { font-weight: 800; font-size: 15px; color: #f0f0f0; }
        .logo-sub { font-size: 11px; color: #8b5cf6; }
        .icon-btn { background: none; border: none; color: #888; font-size: 18px; cursor: pointer; padding: 4px 8px; border-radius: 6px; }
        .nav { display: flex; flex-direction: column; gap: 3px; flex: 1; }
        .nav-btn {
          background: transparent; border: none; color: #555;
          padding: 10px 12px; border-radius: 8px; cursor: pointer;
          display: flex; justify-content: space-between; align-items: center;
          font-size: 13px; font-weight: 500; text-align: left; width: 100%;
          transition: all .15s;
        }
        .nav-btn:hover { color: #bbb; background: rgba(255,255,255,0.03); }
        .nav-active { background: rgba(139,92,246,0.12) !important; color: #c4b5fd !important; font-weight: 700 !important; }
        .nav-count { background: #1e1e2e; color: #a78bfa; border-radius: 20px; padding: 2px 8px; font-size: 11px; font-weight: 700; }
        .side-footer { display: flex; flex-direction: column; gap: 8px; }
        .gen-btn { background: linear-gradient(135deg,#8b5cf6,#ec4899); color: #fff; border: none; border-radius: 10px; padding: 12px; font-weight: 700; font-size: 14px; cursor: pointer; width: 100%; }
        .sched-info { font-size: 11px; color: #333; text-align: center; }
        .logout-btn { background: transparent; border: 1px solid #1a1a28; border-radius: 8px; color: #333; padding: 8px; cursor: pointer; font-size: 12px; width: 100%; }

        .main { flex: 1; display: flex; flex-direction: column; min-width: 0; overflow-x: hidden; }
        .topbar { display: none; }
        .main-header { display: flex; justify-content: space-between; align-items: center; padding: 28px 32px 0; }
        .page-title { font-size: 22px; font-weight: 800; color: #f0f0f0; }
        .refresh-btn { background: #1a1a1a; border: 1px solid #2a2a2a; color: #888; padding: 8px 14px; border-radius: 8px; cursor: pointer; font-size: 13px; }
        .main-content { padding: 24px 32px; flex: 1; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(460px, 1fr)); gap: 20px; }
        .empty { text-align: center; color: #444; margin-top: 80px; font-size: 15px; }
        .sidebar-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 99; backdrop-filter: blur(2px); }

        @keyframes fadeIn { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }

        @media (max-width: 767px) {
          .sidebar {
            position: fixed; top: 0; left: 0; height: 100vh; width: 280px;
            transform: translateX(-100%); transition: transform .25s ease;
            box-shadow: 4px 0 32px rgba(0,0,0,0.6);
          }
          .sidebar-open { transform: translateX(0) !important; }
          .topbar {
            display: flex; align-items: center; justify-content: space-between;
            padding: 12px 16px; background: #0d0d14; border-bottom: 1px solid #1a1a28;
            position: sticky; top: 0; z-index: 50;
          }
          .hamburger { font-size: 22px; }
          .topbar-title { font-weight: 800; font-size: 15px; }
          .gen-btn-sm { background: linear-gradient(135deg,#8b5cf6,#ec4899); color: #fff; border: none; border-radius: 8px; padding: 8px 12px; font-size: 16px; cursor: pointer; }
          .main-header { padding: 16px 16px 0; }
          .page-title { font-size: 17px; }
          .main-content { padding: 14px 16px; }
          .grid { grid-template-columns: 1fr; gap: 14px; }
        }

        @media (min-width: 768px) and (max-width: 1100px) {
          .sidebar { width: 210px; }
          .main-header { padding: 22px 22px 0; }
          .main-content { padding: 20px 22px; }
          .grid { grid-template-columns: 1fr; }
        }

        @media (min-width: 1101px) {
          .topbar { display: none !important; }
          .gen-btn-sm { display: none; }
        }
      `}</style>
    </div>
  );
}
