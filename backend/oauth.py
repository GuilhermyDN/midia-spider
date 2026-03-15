"""
OAuth 2.0 — Meta (Instagram + Facebook) e LinkedIn
Fluxo completo: autorização → callback → troca de token → salva no banco
"""

import os, json, logging, secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode
import httpx
from database import SessionLocal, OAuthToken

logger = logging.getLogger(__name__)

BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:8000")

# ─── OAuth states anti-CSRF ───────────────────────────────────────────────────
_pending_states: set = set()

def _new_state() -> str:
    s = secrets.token_urlsafe(24)
    _pending_states.add(s)
    return s

def _check_state(state: str) -> bool:
    if state in _pending_states:
        _pending_states.discard(state)
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════════
# META (Facebook + Instagram)
# Precisam estar no .env:  META_APP_ID  e  META_APP_SECRET
# No Meta for Developers, adicione como Redirect URI:
#   http://localhost:8000/oauth/meta/callback
# ══════════════════════════════════════════════════════════════════════════════

META_APP_ID     = os.getenv("META_APP_ID", "")
META_APP_SECRET = os.getenv("META_APP_SECRET", "")
META_REDIRECT   = f"{BASE_URL}/oauth/meta/callback"

META_SCOPES = [
    "pages_show_list",
    "pages_manage_posts",
    "pages_read_engagement",
    "instagram_basic",
    "instagram_content_publish",
    "business_management",
]


def meta_auth_url() -> str:
    """Retorna a URL para iniciar o login Meta."""
    if not META_APP_ID:
        raise ValueError("META_APP_ID não configurado no .env")
    state = _new_state()
    params = {
        "client_id":     META_APP_ID,
        "redirect_uri":  META_REDIRECT,
        "scope":         ",".join(META_SCOPES),
        "response_type": "code",
        "state":         state,
    }
    return "https://www.facebook.com/v19.0/dialog/oauth?" + urlencode(params)


def meta_handle_callback(code: str, state: str) -> dict:
    """
    Recebe o code do callback, troca por token de longa duração,
    busca a Page e a conta Instagram vinculada, salva no banco.
    """
    if not _check_state(state):
        raise ValueError("State inválido ou expirado.")

    # 1. Troca code → short-lived user token
    r = httpx.get("https://graph.facebook.com/v19.0/oauth/access_token", params={
        "client_id":     META_APP_ID,
        "client_secret": META_APP_SECRET,
        "redirect_uri":  META_REDIRECT,
        "code":          code,
    }, timeout=15)
    r.raise_for_status()
    short_token = r.json()["access_token"]

    # 2. Troca → long-lived user token (60 dias)
    r2 = httpx.get("https://graph.facebook.com/v19.0/oauth/access_token", params={
        "grant_type":        "fb_exchange_token",
        "client_id":         META_APP_ID,
        "client_secret":     META_APP_SECRET,
        "fb_exchange_token": short_token,
    }, timeout=15)
    r2.raise_for_status()
    d2 = r2.json()
    long_token   = d2["access_token"]
    expires_secs = d2.get("expires_in", 5184000)  # 60 dias default

    # 3. Busca as Pages — múltiplas estratégias
    pages = []

    # Estratégia 1: /me/accounts (páginas pessoais)
    for token_attempt in [long_token, short_token]:
        r3 = httpx.get("https://graph.facebook.com/v19.0/me/accounts", params={
            "access_token": token_attempt,
            "fields": "id,name,access_token,instagram_business_account",
            "limit": 100,
        }, timeout=15)
        r3.raise_for_status()
        resp3 = r3.json()
        logger.info(f"me/accounts response: {json.dumps(resp3)[:500]}")
        pages = resp3.get("data", [])
        if pages:
            break

    # Estratégia 2: via Business Portfolio (para Pages no Business Manager)
    if not pages:
        r_biz = httpx.get("https://graph.facebook.com/v19.0/me/businesses", params={
            "access_token": long_token,
            "fields": "id,name",
        }, timeout=15)
        if r_biz.status_code == 200:
            businesses = r_biz.json().get("data", [])
            logger.info(f"businesses found: {json.dumps(businesses)[:300]}")
            for biz in businesses:
                r_pages = httpx.get(f"https://graph.facebook.com/v19.0/{biz['id']}/owned_pages", params={
                    "access_token": long_token,
                    "fields": "id,name,access_token,instagram_business_account",
                }, timeout=15)
                if r_pages.status_code == 200:
                    biz_pages = r_pages.json().get("data", [])
                    logger.info(f"biz {biz['id']} pages: {json.dumps(biz_pages)[:300]}")
                    pages.extend(biz_pages)
                if pages:
                    break

    # Estratégia 3: busca direta pelo Page ID via env (fallback manual)
    if not pages:
        fallback_page_id = os.getenv("FACEBOOK_PAGE_ID", "")
        if fallback_page_id:
            r_page = httpx.get(f"https://graph.facebook.com/v19.0/{fallback_page_id}", params={
                "access_token": long_token,
                "fields": "id,name,access_token,instagram_business_account",
            }, timeout=15)
            if r_page.status_code == 200:
                page_data = r_page.json()
                logger.info(f"fallback page direct: {json.dumps(page_data)[:300]}")
                if "access_token" in page_data:
                    pages = [page_data]

    if not pages:
        raise ValueError("Nenhuma Facebook Page encontrada. Você precisa gerenciar ao menos uma Page.")

    # Usa a primeira Page (pode ser expandido para seleção futura)
    page = pages[0]
    page_token   = page["access_token"]  # Page token (nunca expira enquanto válido)
    page_id      = page["id"]
    page_name    = page["name"]
    ig_account   = page.get("instagram_business_account", {})
    ig_id        = ig_account.get("id", "")

    extra = {
        "page_id":    page_id,
        "ig_id":      ig_id,
        "all_pages":  [{"id": p["id"], "name": p["name"]} for p in pages],
    }

    # 4. Salva no banco
    db = SessionLocal()
    try:
        token_row = db.query(OAuthToken).filter(OAuthToken.platform == "meta").first()
        if not token_row:
            token_row = OAuthToken(platform="meta")
            db.add(token_row)

        token_row.access_token  = page_token
        token_row.expires_at    = datetime.utcnow() + timedelta(seconds=expires_secs)
        token_row.account_name  = page_name
        token_row.account_id    = page_id
        token_row.extra         = json.dumps(extra)
        token_row.updated_at    = datetime.utcnow()
        db.commit()
    finally:
        db.close()

    logger.info(f"Meta conectado: Page '{page_name}' ({page_id}), IG: {ig_id or 'N/A'}")
    return {"page_name": page_name, "page_id": page_id, "ig_id": ig_id}


def get_meta_token() -> dict | None:
    """Retorna o token Meta salvo ou None."""
    db = SessionLocal()
    try:
        row = db.query(OAuthToken).filter(OAuthToken.platform == "meta").first()
        if not row:
            return None
        extra = json.loads(row.extra or "{}")
        return {
            "access_token": row.access_token,
            "page_id":      row.account_id,
            "ig_id":        extra.get("ig_id", ""),
            "page_name":    row.account_name,
            "expires_at":   row.expires_at,
        }
    finally:
        db.close()


# ══════════════════════════════════════════════════════════════════════════════
# LINKEDIN
# Precisam estar no .env:  LINKEDIN_CLIENT_ID  e  LINKEDIN_CLIENT_SECRET
# No LinkedIn Developer Portal, adicione como Redirect URL:
#   http://localhost:8000/oauth/linkedin/callback
# ══════════════════════════════════════════════════════════════════════════════

LI_CLIENT_ID     = os.getenv("LINKEDIN_CLIENT_ID", "")
LI_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
LI_REDIRECT      = f"{BASE_URL}/oauth/linkedin/callback"

LI_SCOPES = ["openid", "profile", "w_member_social"]


def linkedin_auth_url() -> str:
    """Retorna a URL para iniciar o login LinkedIn."""
    if not LI_CLIENT_ID:
        raise ValueError("LINKEDIN_CLIENT_ID não configurado no .env")
    state = _new_state()
    params = {
        "response_type": "code",
        "client_id":     LI_CLIENT_ID,
        "redirect_uri":  LI_REDIRECT,
        "scope":         " ".join(LI_SCOPES),
        "state":         state,
    }
    return "https://www.linkedin.com/oauth/v2/authorization?" + urlencode(params)


def linkedin_handle_callback(code: str, state: str) -> dict:
    """Troca o code por access_token e salva no banco."""
    if not _check_state(state):
        raise ValueError("State inválido ou expirado.")

    # 1. Troca code → access_token
    r = httpx.post("https://www.linkedin.com/oauth/v2/accessToken", data={
        "grant_type":    "authorization_code",
        "code":          code,
        "redirect_uri":  LI_REDIRECT,
        "client_id":     LI_CLIENT_ID,
        "client_secret": LI_CLIENT_SECRET,
    }, timeout=15)
    r.raise_for_status()
    d = r.json()
    token       = d["access_token"]
    expires_in  = d.get("expires_in", 5184000)

    # 2. Busca perfil do usuário
    r2 = httpx.get("https://api.linkedin.com/v2/userinfo", headers={
        "Authorization": f"Bearer {token}",
    }, timeout=15)
    r2.raise_for_status()
    profile  = r2.json()
    name     = profile.get("name", profile.get("sub", "LinkedIn User"))
    li_id    = profile.get("sub", "")

    # 3. Author URN (para posts pessoais: urn:li:person:{id})
    author_urn = f"urn:li:person:{li_id}"

    extra = {"author_urn": author_urn, "profile": profile}

    # 4. Salva no banco
    db = SessionLocal()
    try:
        row = db.query(OAuthToken).filter(OAuthToken.platform == "linkedin").first()
        if not row:
            row = OAuthToken(platform="linkedin")
            db.add(row)

        row.access_token = token
        row.expires_at   = datetime.utcnow() + timedelta(seconds=expires_in)
        row.account_name = name
        row.account_id   = li_id
        row.extra        = json.dumps(extra)
        row.updated_at   = datetime.utcnow()
        db.commit()
    finally:
        db.close()

    logger.info(f"LinkedIn conectado: '{name}' ({li_id})")
    return {"name": name, "author_urn": author_urn}


def get_linkedin_token() -> dict | None:
    """Retorna o token LinkedIn salvo ou None."""
    db = SessionLocal()
    try:
        row = db.query(OAuthToken).filter(OAuthToken.platform == "linkedin").first()
        if not row:
            return None
        extra = json.loads(row.extra or "{}")
        return {
            "access_token": row.access_token,
            "author_urn":   extra.get("author_urn", ""),
            "name":         row.account_name,
            "expires_at":   row.expires_at,
        }
    finally:
        db.close()


def disconnect_platform(platform: str):
    """Remove o token de uma plataforma do banco."""
    db = SessionLocal()
    try:
        row = db.query(OAuthToken).filter(OAuthToken.platform == platform).first()
        if row:
            db.delete(row)
            db.commit()
    finally:
        db.close()


def get_all_connections() -> dict:
    """Retorna status de conexão de todas as plataformas."""
    meta = get_meta_token()
    li   = get_linkedin_token()
    now  = datetime.utcnow()

    def status(token_data):
        if not token_data:
            return {"connected": False}
        exp = token_data.get("expires_at")
        expired = exp and exp < now
        return {
            "connected":  not expired,
            "expired":    bool(expired),
            "name":       token_data.get("page_name") or token_data.get("name"),
            "expires_at": exp.isoformat() if exp else None,
        }

    return {
        "meta":     {**status(meta),     **({"ig_id": meta["ig_id"], "page_id": meta["page_id"]} if meta else {})},
        "linkedin": {**status(li),       **({"author_urn": li["author_urn"]} if li else {})},
    }
