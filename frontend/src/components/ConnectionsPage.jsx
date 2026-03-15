import React, { useState, useEffect, useCallback } from 'react';

const API = process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000';

// Ícones SVG inline para cada plataforma
const Icons = {
  instagram: (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none">
      <defs>
        <radialGradient id="ig1" cx="30%" cy="107%" r="150%">
          <stop offset="0%" stopColor="#fdf497"/>
          <stop offset="5%" stopColor="#fdf497"/>
          <stop offset="45%" stopColor="#fd5949"/>
          <stop offset="60%" stopColor="#d6249f"/>
          <stop offset="90%" stopColor="#285AEB"/>
        </radialGradient>
      </defs>
      <rect x="2" y="2" width="20" height="20" rx="5.5" fill="url(#ig1)"/>
      <circle cx="12" cy="12" r="4.5" stroke="white" strokeWidth="1.8" fill="none"/>
      <circle cx="17.2" cy="6.8" r="1.2" fill="white"/>
    </svg>
  ),
  facebook: (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="#1877f2">
      <rect width="24" height="24" rx="6" fill="#1877f2"/>
      <path d="M16 8h-2a1 1 0 00-1 1v2h3l-.5 3H13v7h-3v-7H8v-3h2V9a4 4 0 014-4h2v3z" fill="white"/>
    </svg>
  ),
  linkedin: (
    <svg viewBox="0 0 24 24" width="26" height="26">
      <rect width="24" height="24" rx="5" fill="#0a66c2"/>
      <path d="M7 9h2v8H7zM8 8a1.2 1.2 0 110-2.4A1.2 1.2 0 018 8zm3 1h2v1.1C13.4 9.4 14 9 15 9c2 0 3 1.3 3 3.5V17h-2v-4c0-1.2-.4-2-1.4-2-1 0-1.6.7-1.6 2v4h-2V9z" fill="white"/>
    </svg>
  ),
  meta: (
    <svg viewBox="0 0 24 24" width="26" height="26">
      <rect width="24" height="24" rx="5" fill="#0866ff"/>
      <path d="M12 7C9.24 7 7 9.24 7 12s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zm0 8c-1.65 0-3-1.35-3-3s1.35-3 3-3 3 1.35 3 3-1.35 3-3 3z" fill="white"/>
      <path d="M4.5 7.5C4.5 5.84 5.84 4.5 7.5 4.5S10.5 5.84 10.5 7.5" stroke="white" strokeWidth="1.5" fill="none"/>
    </svg>
  ),
};

// Card individual por sub-plataforma (Instagram, Facebook, LinkedIn)
function SubPlatformCard({ icon, name, label, accountName, accountId, connected, expired, color }) {
  return (
    <div style={{
      ...s.subCard,
      borderColor: connected && !expired ? color + '44' : '#1e1e2e',
      opacity: connected ? 1 : 0.5,
    }}>
      <div style={{ ...s.subIconWrap, background: color + '18', border: `1px solid ${color}33` }}>
        {icon}
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={s.subLabel}>{label}</div>
        {connected && accountName ? (
          <div style={s.subAccount}>{accountName}</div>
        ) : (
          <div style={s.subNotConnected}>Não conectado</div>
        )}
        {connected && accountId && (
          <div style={s.subId}>ID: {accountId}</div>
        )}
      </div>
      {connected && !expired && (
        <div style={{ ...s.dot, background: '#10b981' }} title="Conectado" />
      )}
      {expired && (
        <div style={{ ...s.dot, background: '#f97316' }} title="Expirado" />
      )}
    </div>
  );
}

function PlatformCard({ platform, connection, token, onConnect, onDisconnect, connecting }) {
  const connected = connection?.connected;
  const expired   = connection?.expired;

  // Sub-plataformas com dados reais
  const subPlatforms = platform.key === 'meta' ? [
    {
      icon: Icons.instagram,
      label: 'Instagram',
      name: 'instagram',
      color: '#e1306c',
      accountName: connection?.name,
      accountId: connection?.ig_id,
      connected: connected && !!connection?.ig_id,
      expired,
    },
    {
      icon: Icons.facebook,
      label: 'Facebook',
      name: 'facebook',
      color: '#1877f2',
      accountName: connection?.name,
      accountId: connection?.page_id,
      connected: connected && !!connection?.page_id,
      expired,
    },
  ] : [
    {
      icon: Icons.linkedin,
      label: 'LinkedIn',
      name: 'linkedin',
      color: '#0a66c2',
      accountName: connection?.name,
      accountId: connection?.author_urn,
      connected,
      expired,
    },
  ];

  return (
    <div style={{ ...s.card, borderColor: connected ? platform.color + '44' : '#1e1e2e' }}>
      {/* Header */}
      <div style={s.cardHeader}>
        <div style={s.platformInfo}>
          <div style={{ ...s.platformIcon, background: platform.color + '18', border: `1px solid ${platform.color}33` }}>
            {Icons[platform.key] || platform.icon}
          </div>
          <div>
            <div style={s.platformName}>{platform.label}</div>
            <div style={s.platformDesc}>{platform.description}</div>
          </div>
        </div>
        {connected && !expired ? (
          <div style={{ ...s.statusBadge, background: '#10b98118', border: '1px solid #10b98133', color: '#34d399' }}>
            ✅ Conectado
          </div>
        ) : expired ? (
          <div style={{ ...s.statusBadge, background: '#f9731618', border: '1px solid #f9731633', color: '#fb923c' }}>
            ⚠️ Expirado
          </div>
        ) : (
          <div style={{ ...s.statusBadge, background: '#ffffff08', border: '1px solid #2a2a2a', color: '#555' }}>
            Não conectado
          </div>
        )}
      </div>

      {/* Sub-plataformas */}
      <div style={s.subPlatforms}>
        {subPlatforms.map(sp => (
          <SubPlatformCard key={sp.name} {...sp} />
        ))}
      </div>

      {/* Env note */}
      <div style={s.envNote}>
        <span style={{ color: '#555', fontSize: 11 }}>Requer no <code style={{ color: '#a78bfa' }}>.env</code>:</span>
        {platform.envNeeded.map(k => (
          <code key={k} style={s.envKey}>{k}</code>
        ))}
        <a href={platform.docsUrl} target="_blank" rel="noreferrer" style={s.docsLink}>
          Criar app →
        </a>
      </div>

      {/* Ações */}
      <div style={s.actions}>
        {connected && !expired ? (
          <button style={s.disconnectBtn} onClick={() => onDisconnect(platform.key)}>
            Desconectar
          </button>
        ) : (
          <button
            style={{ ...s.connectBtn, background: `linear-gradient(135deg, ${platform.color}, ${platform.color}aa)`, opacity: connecting === platform.key ? 0.7 : 1 }}
            onClick={() => onConnect(platform.key)}
            disabled={connecting === platform.key}
          >
            {connecting === platform.key ? '⏳ Aguardando...' : expired ? '🔄 Reconectar' : `Conectar ${platform.label}`}
          </button>
        )}
      </div>
    </div>
  );
}

const PLATFORMS = [
  {
    key: 'meta',
    label: 'Meta',
    icon: '📘',
    color: '#0866ff',
    description: 'Publica no Instagram e Facebook Page',
    envNeeded: ['META_APP_ID', 'META_APP_SECRET'],
    docsUrl: 'https://developers.facebook.com/apps/',
  },
  {
    key: 'linkedin',
    label: 'LinkedIn',
    icon: '💼',
    color: '#0a66c2',
    description: 'Publica na sua conta pessoal ou organização',
    envNeeded: ['LINKEDIN_CLIENT_ID', 'LINKEDIN_CLIENT_SECRET'],
    docsUrl: 'https://www.linkedin.com/developers/apps',
  },
];

export default function ConnectionsPage({ token }) {
  const [connections, setConnections] = useState({});
  const [connecting, setConnecting]   = useState(null);
  const [toast, setToast]             = useState(null);

  const showToast = (msg, ok = true) => {
    setToast({ msg, ok });
    setTimeout(() => setToast(null), 4000);
  };

  const fetchConnections = useCallback(async () => {
    try {
      const res = await fetch(`${API}/oauth/connections`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) setConnections(await res.json());
    } catch { /**/ }
  }, [token]);

  useEffect(() => { fetchConnections(); }, [fetchConnections]);

  useEffect(() => {
    const handler = (e) => {
      if (e.data?.type !== 'oauth_done') return;
      const { platform, ok } = e.data;
      setConnecting(null);
      if (ok) {
        showToast(`✅ ${platform === 'meta' ? 'Meta' : 'LinkedIn'} conectado com sucesso!`);
        fetchConnections();
      } else {
        showToast(`❌ Falha ao conectar. Tente novamente.`, false);
      }
    };
    window.addEventListener('message', handler);
    return () => window.removeEventListener('message', handler);
  }, [fetchConnections]);

  const handleConnect = async (platform) => {
    setConnecting(platform);
    try {
      const res = await fetch(`${API}/oauth/${platform}/start`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const err = await res.json();
        showToast(`❌ ${err.detail}`, false);
        setConnecting(null);
        return;
      }
      const { url } = await res.json();
      const w = 600, h = 700;
      const left = window.screenX + (window.outerWidth - w) / 2;
      const top  = window.screenY + (window.outerHeight - h) / 2;
      window.open(url, `oauth_${platform}`, `width=${w},height=${h},left=${left},top=${top},toolbar=no,menubar=no`);
      setTimeout(() => setConnecting(null), 120000);
    } catch {
      showToast('Erro ao iniciar conexão', false);
      setConnecting(null);
    }
  };

  const handleDisconnect = async (platform) => {
    try {
      const res = await fetch(`${API}/oauth/${platform}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        showToast(`${platform} desconectado`);
        fetchConnections();
      }
    } catch { showToast('Erro ao desconectar', false); }
  };

  return (
    <div style={s.root}>
      {toast && (
        <div style={{ ...s.toast, background: toast.ok ? '#10b981' : '#ef4444' }}>{toast.msg}</div>
      )}

      <div style={s.intro}>
        <div style={s.introTitle}>Contas Sociais</div>
        <div style={s.introSub}>
          Conecte suas contas para publicar automaticamente quando aprovar um post.
          O login é feito diretamente com sua conta — sem digitar tokens manualmente.
        </div>
      </div>

      <div style={s.cards}>
        {PLATFORMS.map(p => (
          <PlatformCard
            key={p.key}
            platform={p}
            connection={connections[p.key] || {}}
            token={token}
            onConnect={handleConnect}
            onDisconnect={handleDisconnect}
            connecting={connecting}
          />
        ))}
      </div>

      <div style={s.setupGuide}>
        <div style={s.guideTitle}>⚙️ Como configurar</div>
        <div style={s.guideSteps}>
          {[
            { n: '1', text: 'Crie um app em Meta for Developers ou LinkedIn Developer Portal' },
            { n: '2', text: 'Adicione a Redirect URI no portal do app (use ngrok para Meta)' },
            { n: '3', text: 'Copie o App ID/Secret e cole no arquivo .env do backend' },
            { n: '4', text: 'Reinicie o backend e clique em "Conectar" aqui' },
          ].map(step => (
            <div key={step.n} style={s.guideStep}>
              <div style={s.guideNum}>{step.n}</div>
              <div style={s.guideText}>{step.text}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

const s = {
  root: { display: 'flex', flexDirection: 'column', gap: 24 },
  toast: {
    position: 'fixed', top: 20, right: 20, zIndex: 200,
    padding: '12px 20px', borderRadius: 10, color: '#fff', fontWeight: 600, fontSize: 14,
    boxShadow: '0 4px 20px rgba(0,0,0,.5)',
  },
  intro: { marginBottom: 4 },
  introTitle: { fontSize: 18, fontWeight: 700, color: '#f0f0f0', marginBottom: 8 },
  introSub: { fontSize: 13, color: '#666', lineHeight: 1.6, maxWidth: 600 },
  cards: { display: 'flex', flexDirection: 'column', gap: 16 },
  card: {
    background: '#111118', border: '1px solid #1e1e2e', borderRadius: 18,
    padding: 24, display: 'flex', flexDirection: 'column', gap: 16,
    transition: 'border-color .3s',
  },
  cardHeader: { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' },
  platformInfo: { display: 'flex', gap: 16, alignItems: 'flex-start' },
  platformIcon: { width: 52, height: 52, borderRadius: 14, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 },
  platformName: { fontWeight: 700, fontSize: 16, color: '#f0f0f0', marginBottom: 4 },
  platformDesc: { fontSize: 12, color: '#666' },
  statusBadge: { padding: '6px 14px', borderRadius: 20, fontSize: 12, fontWeight: 700, flexShrink: 0 },
  subPlatforms: { display: 'flex', gap: 12, flexWrap: 'wrap' },
  subCard: {
    flex: '1 1 180px', minWidth: 160,
    background: '#0d0d18', border: '1px solid #1e1e2e', borderRadius: 14,
    padding: '14px 16px', display: 'flex', alignItems: 'center', gap: 12,
    transition: 'border-color .3s',
  },
  subIconWrap: { width: 44, height: 44, borderRadius: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 },
  subLabel: { fontWeight: 700, fontSize: 13, color: '#d0d0e0', marginBottom: 2 },
  subAccount: { fontSize: 12, color: '#a78bfa', fontWeight: 600 },
  subNotConnected: { fontSize: 11, color: '#444' },
  subId: { fontSize: 10, color: '#444', marginTop: 2, fontFamily: 'monospace' },
  dot: { width: 8, height: 8, borderRadius: '50%', flexShrink: 0, marginLeft: 'auto' },
  envNote: { display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  envKey: { background: '#1a1a28', color: '#a78bfa', fontSize: 11, padding: '3px 8px', borderRadius: 6, fontFamily: 'monospace' },
  docsLink: { color: '#8b5cf6', fontSize: 11, marginLeft: 4 },
  actions: { display: 'flex', gap: 10 },
  connectBtn: {
    color: '#fff', border: 'none', borderRadius: 10, padding: '11px 22px',
    fontWeight: 700, fontSize: 14, cursor: 'pointer', transition: 'opacity .2s',
    boxShadow: '0 4px 16px rgba(0,0,0,.3)',
  },
  disconnectBtn: {
    background: 'transparent', border: '1px solid #2a2a2a', color: '#666',
    borderRadius: 10, padding: '10px 18px', fontWeight: 600, fontSize: 13, cursor: 'pointer',
  },
  setupGuide: { background: '#0d0d14', border: '1px solid #1a1a28', borderRadius: 16, padding: 24 },
  guideTitle: { fontWeight: 700, fontSize: 14, color: '#a78bfa', marginBottom: 16 },
  guideSteps: { display: 'flex', flexDirection: 'column', gap: 12 },
  guideStep: { display: 'flex', gap: 14, alignItems: 'flex-start' },
  guideNum: {
    width: 26, height: 26, borderRadius: '50%', background: 'rgba(139,92,246,0.15)',
    border: '1px solid rgba(139,92,246,0.3)', color: '#a78bfa', fontWeight: 700,
    fontSize: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
  },
  guideText: { fontSize: 13, color: '#666', lineHeight: 1.5, paddingTop: 4 },
};
