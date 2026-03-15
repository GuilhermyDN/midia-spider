"""
Agendador do job diário + função de geração com logs em tempo real.
"""

import logging
import os
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

SCHEDULE_HOUR   = int(os.getenv("SCHEDULE_HOUR",   "8"))
SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "0"))


def run_daily_generation():
    """Job principal — coleta, gera, salva. Emite logs para o frontend em tempo real."""
    from collector       import get_top_articles_for_posts
    from generator       import generate_daily_batch
    from image_generator import generate_for_post
    from database        import SessionLocal, Post
    from auth_state      import generation_state

    generation_state.start()
    logger.info("=== Geração diária iniciada ===")

    try:
        # ── Passo 1: coleta ──
        generation_state.log("🔍 Conectando aos feeds RSS...", "step")
        articles = get_top_articles_for_posts(n=4)

        if not articles:
            generation_state.log("❌ Nenhum artigo encontrado. Verifique os feeds.", "error")
            generation_state.finish(success=False)
            return

        generation_state.log(f"✅ {len(articles)} artigos relevantes coletados", "success")

        # ── Passo 2: ranking ──
        generation_state.log("📊 Ranqueando por relevância e frescor...", "step")
        top = articles[:2]
        for a in top:
            generation_state.log(f"   📰 {a['title'][:70]}...", "info")

        # ── Passo 3–4: geração com IA ──
        generation_state.log("🤖 Gerando post 1/2 com Claude AI...", "step")
        posts_data = generate_daily_batch(articles)

        if not posts_data:
            generation_state.log("❌ Falha na geração. Verifique a ANTHROPIC_API_KEY.", "error")
            generation_state.finish(success=False)
            return

        generation_state.log(f"✅ Post 1 gerado — tom: {posts_data[0].get('tom', '?')}", "success")

        if len(posts_data) > 1:
            generation_state.log("🤖 Gerando post 2/2 com Claude AI...", "step")
            generation_state.log(f"✅ Post 2 gerado — tom: {posts_data[1].get('tom', '?')}", "success")

        # ── Passo 5–6: imagens ──
        db = SessionLocal()
        try:
            saved = 0
            for i, p in enumerate(posts_data):
                generation_state.log(f"🎨 Gerando imagem {i+1}/2...", "step")
                try:
                    image_path = generate_for_post(p, index=i)
                    image_filename = os.path.basename(image_path)
                    generation_state.log(f"✅ Imagem {i+1} pronta", "success")
                except Exception as img_err:
                    image_filename = None
                    generation_state.log(f"⚠️  Imagem {i+1} falhou: {img_err}", "warning")

                post = Post(
                    title=p["title"],
                    caption=p["caption"],
                    hashtags=p["hashtags"],
                    source_url=p.get("source_url"),
                    source_title=p.get("source_title"),
                    batch_id=p.get("batch_id"),
                    image_path=image_filename,
                    status="draft",
                )
                db.add(post)
                saved += 1

            # ── Passo 7: salva ──
            generation_state.log("💾 Salvando rascunhos no banco...", "step")
            db.commit()
            generation_state.log(f"✅ {saved} posts prontos para aprovação!", "success")

        finally:
            db.close()

        # ── Passo 8: finaliza ──
        generation_state.log("🚀 Tudo certo! Acesse a aba 'Para Aprovar'.", "step")
        generation_state.finish(success=True)
        logger.info(f"=== Geração concluída: {saved} posts ===")

    except Exception as e:
        logger.exception(f"Erro na geração: {e}")
        generation_state.log(f"❌ Erro inesperado: {e}", "error")
        generation_state.finish(success=False)


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")
    scheduler.add_job(
        func=run_daily_generation,
        trigger=CronTrigger(hour=SCHEDULE_HOUR, minute=SCHEDULE_MINUTE, timezone="America/Sao_Paulo"),
        id="daily_post_generation",
        name="Geração Diária de Posts",
        replace_existing=True,
        misfire_grace_time=3600,
    )
    logger.info(f"Scheduler: geração diária às {SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d} (Brasília)")
    return scheduler
