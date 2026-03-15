import React, { useState } from 'react';

const STATUS_COLORS = {
  draft: '#f59e0b',
  approved: '#10b981',
  rejected: '#ef4444',
  published: '#6366f1',
};

const STATUS_LABELS = {
  draft: '⏳ Rascunho',
  approved: '✅ Aprovado',
  rejected: '❌ Rejeitado',
  published: '🚀 Publicado',
};

export default function PostCard({ post, onAction, onSave }) {
  const [editing, setEditing] = useState(false);
  const [caption, setCaption] = useState(post.caption);
  const [hashtags, setHashtags] = useState(post.hashtags);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleSave = async () => {
    setLoading(true);
    await onSave(post.id, { caption, hashtags });
    setEditing(false);
    setLoading(false);
  };

  const copyAll = () => {
    const full = `${caption}\n\n${hashtags}`;
    navigator.clipboard.writeText(full);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const statusColor = STATUS_COLORS[post.status] || '#888';
  const statusLabel = STATUS_LABELS[post.status] || post.status;

  return (
    <div style={styles.card}>
      {/* Header */}
      <div style={styles.header}>
        <div style={styles.titleRow}>
          <span style={styles.postTitle}>{post.title}</span>
          <span style={{ ...styles.badge, background: statusColor + '22', color: statusColor, border: `1px solid ${statusColor}44` }}>
            {statusLabel}
          </span>
        </div>
        {post.source_title && (
          <a href={post.source_url} target="_blank" rel="noreferrer" style={styles.sourceLink}>
            🔗 {post.source_title.substring(0, 60)}...
          </a>
        )}
        <div style={styles.meta}>
          {new Date(post.created_at).toLocaleString('pt-BR')}
        </div>
      </div>

      {/* Body */}
      {editing ? (
        <div style={styles.editArea}>
          <label style={styles.label}>Legenda</label>
          <textarea
            value={caption}
            onChange={e => setCaption(e.target.value)}
            style={styles.textarea}
            rows={10}
          />
          <label style={styles.label}>Hashtags</label>
          <textarea
            value={hashtags}
            onChange={e => setHashtags(e.target.value)}
            style={{ ...styles.textarea, rows: 3, minHeight: 60 }}
            rows={3}
          />
        </div>
      ) : (
        <div style={styles.preview}>
          <div style={styles.previewPhone}>
            <div style={styles.instagramHeader}>
              <div style={styles.avatar} />
              <div>
                <div style={styles.accountName}>@seuinstagram</div>
                <div style={styles.accountSub}>Tech • IA • Dev</div>
              </div>
            </div>
            {post.image_path && (
              <img
                src={`${process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000'}/images/${post.image_path}`}
                alt="Post gerado"
                style={styles.postImage}
              />
            )}
            <div style={styles.captionText}>{caption}</div>
            <div style={styles.hashtagText}>{hashtags}</div>
          </div>
        </div>
      )}

      {/* Actions */}
      <div style={styles.actions}>
        {post.status === 'draft' && (
          <>
            <button
              style={{ ...styles.btn, ...styles.btnApprove }}
              onClick={() => { setLoading(true); onAction(post.id, 'approve').finally(() => setLoading(false)); }}
              disabled={loading}
            >
              ✅ Aprovar
            </button>
            <button
              style={{ ...styles.btn, ...styles.btnReject }}
              onClick={() => { setLoading(true); onAction(post.id, 'reject').finally(() => setLoading(false)); }}
              disabled={loading}
            >
              ❌ Rejeitar
            </button>
          </>
        )}

        {editing ? (
          <>
            <button style={{ ...styles.btn, ...styles.btnSave }} onClick={handleSave} disabled={loading}>
              💾 {loading ? 'Salvando...' : 'Salvar'}
            </button>
            <button style={{ ...styles.btn, ...styles.btnGhost }} onClick={() => { setCaption(post.caption); setHashtags(post.hashtags); setEditing(false); }}>
              Cancelar
            </button>
          </>
        ) : (
          <button style={{ ...styles.btn, ...styles.btnGhost }} onClick={() => setEditing(true)}>
            ✏️ Editar
          </button>
        )}

        <button style={{ ...styles.btn, ...styles.btnCopy }} onClick={copyAll}>
          {copied ? '✅ Copiado!' : '📋 Copiar tudo'}
        </button>
      </div>
    </div>
  );
}

const styles = {
  card: {
    background: '#1a1a1a',
    border: '1px solid #2a2a2a',
    borderRadius: 16,
    padding: 24,
    display: 'flex',
    flexDirection: 'column',
    gap: 16,
  },
  header: { display: 'flex', flexDirection: 'column', gap: 6 },
  titleRow: { display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 },
  postTitle: { fontWeight: 700, fontSize: 15, color: '#f0f0f0', flex: 1 },
  badge: { padding: '3px 10px', borderRadius: 20, fontSize: 12, fontWeight: 600, whiteSpace: 'nowrap' },
  sourceLink: { color: '#6366f1', fontSize: 12, textDecoration: 'none' },
  meta: { color: '#555', fontSize: 11 },
  editArea: { display: 'flex', flexDirection: 'column', gap: 8 },
  label: { fontSize: 12, color: '#888', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 1 },
  textarea: {
    background: '#111',
    border: '1px solid #333',
    borderRadius: 8,
    color: '#f0f0f0',
    padding: '10px 12px',
    fontSize: 14,
    lineHeight: 1.6,
    resize: 'vertical',
    minHeight: 160,
    fontFamily: 'inherit',
    width: '100%',
  },
  preview: { display: 'flex', justifyContent: 'center' },
  previewPhone: {
    background: '#111',
    border: '1px solid #2a2a2a',
    borderRadius: 12,
    padding: 16,
    maxWidth: 380,
    width: '100%',
  },
  instagramHeader: { display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 },
  avatar: { width: 36, height: 36, borderRadius: '50%', background: 'linear-gradient(135deg,#f09433,#e6683c,#dc2743,#cc2366,#bc1888)' },
  accountName: { fontWeight: 700, fontSize: 13 },
  accountSub: { color: '#888', fontSize: 11 },
  captionText: { fontSize: 13, lineHeight: 1.7, color: '#e0e0e0', whiteSpace: 'pre-wrap', marginBottom: 10 },
  postImage: { width: '100%', borderRadius: 8, marginBottom: 12, display: 'block' },
  hashtagText: { fontSize: 12, color: '#6366f1', lineHeight: 1.8 },
  actions: { display: 'flex', gap: 8, flexWrap: 'wrap' },
  btn: { padding: '8px 16px', borderRadius: 8, border: 'none', cursor: 'pointer', fontSize: 13, fontWeight: 600, transition: 'opacity .2s' },
  btnApprove: { background: '#10b981', color: '#fff' },
  btnReject: { background: '#ef4444', color: '#fff' },
  btnSave: { background: '#6366f1', color: '#fff' },
  btnGhost: { background: '#2a2a2a', color: '#aaa' },
  btnCopy: { background: '#2a2a2a', color: '#f0f0f0', marginLeft: 'auto' },
};
