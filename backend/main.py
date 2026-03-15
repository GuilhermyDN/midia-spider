"""
API principal — FastAPI
"""

import logging
import os
import threading
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Post, PostStatus, PublishJob, get_db, init_db
from scheduler import create_scheduler, run_daily_generation

# URL pública do backend (ngrok em dev, domínio real em prod)
PUBLIC_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:8000")

def _public_image_url(image_path: Optional[str]) -> Optional[str]:
    """Monta URL pública da imagem, usando APP_BASE_URL se configurado."""
    if not image_path:
        return None
    return f"{PUBLIC_BASE_URL}/images/{image_path}"
from auth_state import login as auth_login, validate_token, logout, generation_state
from publisher import publish, is_platform_configured, PLATFORMS
from oauth import (
    meta_auth_url, meta_handle_callback,
    linkedin_auth_url, linkedin_handle_callback,
    get_all_connections, disconnect_platform,
)
from fastapi.responses import HTMLResponse, RedirectResponse

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


# ─── Schemas ──────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str

class UpdatePostRequest(BaseModel):
    caption: Optional[str] = None
    hashtags: Optional[str] = None
    status: Optional[str] = None

class PostResponse(BaseModel):
    id: int
    title: str
    caption: str
    hashtags: str
    source_url: Optional[str]
    source_title: Optional[str]
    image_path: Optional[str]
    status: str
    batch_id: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class PublishJobResponse(BaseModel):
    id: int
    post_id: int
    platform: str
    status: str
    post_url: Optional[str]
    error_msg: Optional[str]
    created_at: datetime
    published_at: Optional[datetime]
    class Config:
        from_attributes = True


# ─── Auth dependency ──────────────────────────────────────────────────────────

def require_auth(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Token inválido")
    token = authorization.split(" ", 1)[1]
    if not validate_token(token):
        raise HTTPException(401, "Token inválido ou expirado. Faça login novamente.")
    return token


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler = create_scheduler()
    scheduler.start()
    app.state.scheduler = scheduler
    yield
    scheduler.shutdown()


app = FastAPI(title="Mídia Spider API", version="2.0.0", lifespan=lifespan)

STATIC_IMAGES_DIR = os.path.join(os.path.dirname(__file__), "static", "images")
os.makedirs(STATIC_IMAGES_DIR, exist_ok=True)
app.mount("/images", StaticFiles(directory=STATIC_IMAGES_DIR), name="images")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Auth ─────────────────────────────────────────────────────────────────────

@app.post("/auth/login")
def login(req: LoginRequest):
    token = auth_login(req.username, req.password)
    if not token:
        raise HTTPException(401, "Usuário ou senha incorretos")
    return {"token": token, "username": req.username}

@app.post("/auth/logout")
def do_logout(token: str = Depends(require_auth)):
    logout(token)
    return {"ok": True}


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "ts": datetime.utcnow().isoformat()}


# ─── Posts ────────────────────────────────────────────────────────────────────

@app.get("/posts", response_model=List[PostResponse])
def list_posts(status: Optional[str] = None, limit: int = 50,
               db: Session = Depends(get_db), _=Depends(require_auth)):
    q = db.query(Post).order_by(Post.created_at.desc())
    if status:
        q = q.filter(Post.status == status)
    return q.limit(limit).all()

@app.get("/posts/{post_id}", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db), _=Depends(require_auth)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p: raise HTTPException(404, "Post não encontrado")
    return p

@app.patch("/posts/{post_id}", response_model=PostResponse)
def update_post(post_id: int, data: UpdatePostRequest,
                db: Session = Depends(get_db), _=Depends(require_auth)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p: raise HTTPException(404, "Post não encontrado")
    if data.caption  is not None: p.caption  = data.caption
    if data.hashtags is not None: p.hashtags = data.hashtags
    if data.status   is not None:
        if data.status not in [s.value for s in PostStatus]:
            raise HTTPException(400, f"Status inválido: {data.status}")
        p.status = data.status
        if data.status == "published": p.published_at = datetime.utcnow()
    p.updated_at = datetime.utcnow()
    db.commit(); db.refresh(p)
    return p

@app.post("/posts/{post_id}/reject", response_model=PostResponse)
def reject_post(post_id: int, db: Session = Depends(get_db), _=Depends(require_auth)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p: raise HTTPException(404)
    p.status = "rejected"; p.updated_at = datetime.utcnow()
    db.commit(); db.refresh(p)
    return p


# ─── Approve → cria fila de publicação ───────────────────────────────────────

def _enqueue_and_publish(post_id: int, caption: str, hashtags: str, image_path: Optional[str]):
    """Roda em thread — cria jobs e tenta publicar em cada plataforma."""
    from database import SessionLocal
    db = SessionLocal()
    try:
        for platform in PLATFORMS:
            configured = is_platform_configured(platform)
            job = PublishJob(
                post_id=post_id,
                platform=platform,
                status="queued" if configured else "pending_config",
            )
            db.add(job)
            db.commit()
            db.refresh(job)

            if not configured:
                logger.info(f"{platform}: tokens não configurados → pending_config")
                continue

            job.status = "publishing"
            db.commit()

            result = publish(platform, caption, hashtags, image_path)

            if result.get("ok"):
                job.status = "published"
                job.post_url = result.get("post_url", "")
                job.published_at = datetime.utcnow()
            else:
                job.status = "failed"
                job.error_msg = result.get("error", "Erro desconhecido")

            db.commit()
            logger.info(f"{platform}: {job.status}")
    finally:
        db.close()


@app.post("/posts/{post_id}/approve", response_model=PostResponse)
def approve_post(post_id: int, db: Session = Depends(get_db), _=Depends(require_auth)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p: raise HTTPException(404, "Post não encontrado")

    p.status = "approved"
    p.updated_at = datetime.utcnow()
    db.commit(); db.refresh(p)

    # Dispara publicação em background
    image_url = _public_image_url(p.image_path)

    t = threading.Thread(
        target=_enqueue_and_publish,
        args=(p.id, p.caption, p.hashtags, image_url),
        daemon=True,
    )
    t.start()

    logger.info(f"Post #{post_id} aprovado — fila de publicação disparada")
    return p


# ─── Fila de publicação ───────────────────────────────────────────────────────

@app.get("/queue", response_model=List[PublishJobResponse])
def get_queue(status: Optional[str] = None, limit: int = 100,
              db: Session = Depends(get_db), _=Depends(require_auth)):
    q = db.query(PublishJob).order_by(PublishJob.created_at.desc())
    if status: q = q.filter(PublishJob.status == status)
    return q.limit(limit).all()

@app.get("/queue/post/{post_id}", response_model=List[PublishJobResponse])
def get_queue_for_post(post_id: int, db: Session = Depends(get_db), _=Depends(require_auth)):
    return db.query(PublishJob).filter(PublishJob.post_id == post_id).all()

@app.post("/queue/{job_id}/retry")
def retry_job(job_id: int, db: Session = Depends(get_db), _=Depends(require_auth)):
    job = db.query(PublishJob).filter(PublishJob.id == job_id).first()
    if not job: raise HTTPException(404)
    if job.status not in ("failed", "pending_config"):
        raise HTTPException(400, "Só é possível retentar jobs com status failed ou pending_config")

    post = db.query(Post).filter(Post.id == job.post_id).first()
    if not post: raise HTTPException(404, "Post não encontrado")

    image_url = _public_image_url(post.image_path)

    def _retry():
        from database import SessionLocal as SL
        _db = SL()
        try:
            j = _db.query(PublishJob).filter(PublishJob.id == job_id).first()
            j.status = "publishing"; _db.commit()
            result = publish(j.platform, post.caption, post.hashtags, image_url)
            if result.get("ok"):
                j.status = "published"; j.published_at = datetime.utcnow()
                j.post_url = result.get("post_url", ""); j.error_msg = None
            else:
                j.status = "failed"; j.error_msg = result.get("error", "")
            _db.commit()
        finally:
            _db.close()

    threading.Thread(target=_retry, daemon=True).start()
    return {"message": f"Retentativa iniciada para job #{job_id}"}


# ─── Geração ──────────────────────────────────────────────────────────────────

@app.post("/generate/now")
def generate_now(_=Depends(require_auth)):
    if generation_state.running:
        return {"message": "Geração já está em andamento."}
    t = threading.Thread(target=run_daily_generation, daemon=True)
    t.start()
    return {"message": "Geração iniciada."}

@app.get("/generate/status")
def generation_status(_=Depends(require_auth)):
    return generation_state.snapshot()


# ─── OAuth ────────────────────────────────────────────────────────────────────

_CALLBACK_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Conectado!</title>
<style>
  body{{margin:0;background:#04020f;color:#f0f0f0;font-family:sans-serif;
        display:flex;align-items:center;justify-content:center;height:100vh;flex-direction:column;gap:16px}}
  .icon{{font-size:56px}} .msg{{font-size:20px;font-weight:700}} .sub{{color:#888;font-size:14px}}
</style></head>
<body>
  <div class="icon">{icon}</div>
  <div class="msg">{title}</div>
  <div class="sub">{sub}</div>
  <script>
    // Avisa o opener (painel) que a conexão foi feita e fecha o popup
    if(window.opener){{ window.opener.postMessage({{type:"oauth_done",platform:"{platform}",ok:{ok_js}}}, "*"); }}
    setTimeout(()=>window.close(), 2000);
  </script>
</body></html>"""

@app.get("/oauth/meta/start")
def oauth_meta_start(_=Depends(require_auth)):
    try:
        url = meta_auth_url()
        return {"url": url}
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.get("/oauth/meta/callback")
def oauth_meta_callback(code: str = None, state: str = None, error: str = None):
    if error or not code:
        html = _CALLBACK_HTML.format(icon="❌", title="Conexão cancelada", sub=error or "Tente novamente", platform="meta", ok_js="false")
        return HTMLResponse(html)
    try:
        info = meta_handle_callback(code, state)
        html = _CALLBACK_HTML.format(
            icon="✅", title=f"Meta conectado!",
            sub=f"Page: {info['page_name']}" + (f" | IG: {info['ig_id']}" if info.get('ig_id') else ""),
            platform="meta", ok_js="true"
        )
        return HTMLResponse(html)
    except Exception as e:
        logger.error(f"Meta callback error: {e}")
        html = _CALLBACK_HTML.format(icon="❌", title="Erro ao conectar", sub=str(e)[:120], platform="meta", ok_js="false")
        return HTMLResponse(html)

@app.get("/oauth/linkedin/start")
def oauth_linkedin_start(_=Depends(require_auth)):
    try:
        url = linkedin_auth_url()
        return {"url": url}
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.get("/oauth/linkedin/callback")
def oauth_linkedin_callback(code: str = None, state: str = None, error: str = None):
    if error or not code:
        html = _CALLBACK_HTML.format(icon="❌", title="Conexão cancelada", sub=error or "Tente novamente", platform="linkedin", ok_js="false")
        return HTMLResponse(html)
    try:
        info = linkedin_handle_callback(code, state)
        html = _CALLBACK_HTML.format(
            icon="✅", title="LinkedIn conectado!",
            sub=f"Conta: {info['name']}",
            platform="linkedin", ok_js="true"
        )
        return HTMLResponse(html)
    except Exception as e:
        logger.error(f"LinkedIn callback error: {e}")
        html = _CALLBACK_HTML.format(icon="❌", title="Erro ao conectar", sub=str(e)[:120], platform="linkedin", ok_js="false")
        return HTMLResponse(html)

@app.get("/oauth/connections")
def get_connections(_=Depends(require_auth)):
    return get_all_connections()

@app.delete("/oauth/{platform}")
def disconnect(platform: str, _=Depends(require_auth)):
    if platform not in ("meta", "linkedin"):
        raise HTTPException(400, "Plataforma inválida")
    disconnect_platform(platform)
    return {"ok": True, "message": f"{platform} desconectado"}


# ─── Stats ────────────────────────────────────────────────────────────────────

@app.get("/stats")
def get_stats(db: Session = Depends(get_db), _=Depends(require_auth)):
    return {
        "total":     db.query(Post).count(),
        "draft":     db.query(Post).filter(Post.status == "draft").count(),
        "approved":  db.query(Post).filter(Post.status == "approved").count(),
        "rejected":  db.query(Post).filter(Post.status == "rejected").count(),
        "published": db.query(Post).filter(Post.status == "published").count(),
        "queue": {
            "queued":         db.query(PublishJob).filter(PublishJob.status == "queued").count(),
            "published":      db.query(PublishJob).filter(PublishJob.status == "published").count(),
            "failed":         db.query(PublishJob).filter(PublishJob.status == "failed").count(),
            "pending_config": db.query(PublishJob).filter(PublishJob.status == "pending_config").count(),
        }
    }
