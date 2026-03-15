"""
Publisher — publica posts usando tokens OAuth salvos no banco.
"""

import logging, httpx
from typing import Optional
from oauth import get_meta_token, get_linkedin_token

logger = logging.getLogger(__name__)
PLATFORMS = ["instagram", "facebook", "linkedin"]


def publish_instagram(caption: str, hashtags: str, image_url: Optional[str] = None) -> dict:
    creds = get_meta_token()
    if not creds:
        return {"ok": False, "error": "Conta Meta não conectada. Conecte em Configurações → Contas."}

    ig_id = creds.get("ig_id")
    if not ig_id:
        return {"ok": False, "error": "Nenhuma conta Instagram Business vinculada à Page conectada."}

    token = creds["access_token"]
    full_text = f"{caption}\n\n{hashtags}"

    try:
        # Passo 1 — cria container de mídia
        params = {"caption": full_text, "access_token": token}
        if image_url:
            params["image_url"]  = image_url
            params["media_type"] = "IMAGE"
        else:
            return {"ok": False, "error": "Instagram exige imagem. Gere um post com imagem."}

        r = httpx.post(f"https://graph.facebook.com/v19.0/{ig_id}/media", params=params, timeout=30)
        r.raise_for_status()
        container_id = r.json().get("id")

        # Passo 2 — publica
        r2 = httpx.post(f"https://graph.facebook.com/v19.0/{ig_id}/media_publish", params={
            "creation_id": container_id, "access_token": token,
        }, timeout=30)
        r2.raise_for_status()
        post_id = r2.json().get("id", "")
        logger.info(f"Instagram publicado: {post_id}")
        return {"ok": True, "post_id": post_id, "post_url": f"https://www.instagram.com/p/{post_id}/"}

    except httpx.HTTPStatusError as e:
        err = e.response.json().get("error", {}).get("message", str(e))
        logger.error(f"Instagram error: {err}")
        return {"ok": False, "error": err}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def publish_facebook(caption: str, hashtags: str, image_url: Optional[str] = None) -> dict:
    creds = get_meta_token()
    if not creds:
        return {"ok": False, "error": "Conta Meta não conectada. Conecte em Configurações → Contas."}

    page_id = creds["page_id"]
    token   = creds["access_token"]
    full_text = f"{caption}\n\n{hashtags}"

    try:
        if image_url:
            r = httpx.post(f"https://graph.facebook.com/v19.0/{page_id}/photos", params={
                "url": image_url, "caption": full_text, "access_token": token,
            }, timeout=30)
        else:
            r = httpx.post(f"https://graph.facebook.com/v19.0/{page_id}/feed", params={
                "message": full_text, "access_token": token,
            }, timeout=30)
        r.raise_for_status()
        post_id = r.json().get("id", "")
        logger.info(f"Facebook publicado: {post_id}")
        return {"ok": True, "post_id": post_id, "post_url": f"https://www.facebook.com/{post_id}"}

    except httpx.HTTPStatusError as e:
        err = e.response.json().get("error", {}).get("message", str(e))
        return {"ok": False, "error": err}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def publish_linkedin(caption: str, hashtags: str, image_url: Optional[str] = None) -> dict:
    creds = get_linkedin_token()
    if not creds:
        return {"ok": False, "error": "Conta LinkedIn não conectada. Conecte em Configurações → Contas."}

    token      = creds["access_token"]
    author_urn = creds["author_urn"]
    full_text  = f"{caption}\n\n{hashtags}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type":  "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    payload = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": full_text},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }

    try:
        r = httpx.post("https://api.linkedin.com/v2/ugcPosts", headers=headers, json=payload, timeout=30)
        r.raise_for_status()
        post_id = r.headers.get("x-restli-id", "")
        logger.info(f"LinkedIn publicado: {post_id}")
        return {"ok": True, "post_id": post_id, "post_url": f"https://www.linkedin.com/feed/update/{post_id}/"}

    except httpx.HTTPStatusError as e:
        try:
            err = e.response.json().get("message", str(e))
        except Exception:
            err = str(e)
        return {"ok": False, "error": err}
    except Exception as e:
        return {"ok": False, "error": str(e)}


PUBLISH_FUNCTIONS = {
    "instagram": publish_instagram,
    "facebook":  publish_facebook,
    "linkedin":  publish_linkedin,
}


def is_platform_configured(platform: str) -> bool:
    if platform in ("instagram", "facebook"):
        t = get_meta_token()
        return bool(t and t.get("access_token"))
    if platform == "linkedin":
        t = get_linkedin_token()
        return bool(t and t.get("access_token"))
    return False


def publish(platform: str, caption: str, hashtags: str, image_url: Optional[str] = None) -> dict:
    fn = PUBLISH_FUNCTIONS.get(platform)
    if not fn:
        return {"ok": False, "error": f"Plataforma desconhecida: {platform}"}
    return fn(caption, hashtags, image_url)
