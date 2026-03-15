"""
Gerador de posts para Instagram usando Claude API.
Recebe um artigo e gera legenda completa + hashtags + variação de tom.
"""

import anthropic
import os
import uuid
import logging
from typing import Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Toms disponíveis para variar os posts
TONS = [
    {
        "nome": "educativo",
        "descricao": "Tom didático, explica o conceito de forma clara, usa analogias simples. Ideal para quem não é especialista."
    },
    {
        "nome": "provocativo",
        "descricao": "Tom que questiona, provoca reflexão, usa perguntas retóricas. Gera debate nos comentários."
    },
    {
        "nome": "bastidores",
        "descricao": "Tom de insider, compartilha o que tem por trás da notícia, o que isso significa na prática."
    },
    {
        "nome": "futurista",
        "descricao": "Tom visionário, projeta o impacto desta notícia no futuro da tecnologia e da sociedade."
    },
]

PROMPT_SISTEMA = """Você é um especialista em criação de conteúdo para Instagram no nicho de Tecnologia, Inteligência Artificial e Desenvolvimento de Software.

Seu público é brasileiro, curioso sobre tecnologia, vai de entusiastas a desenvolvedores profissionais.

Regras para criação de posts:
- A legenda deve ter entre 150 e 300 palavras
- Comece sempre com um gancho forte (primeira linha que prende a atenção)
- Use emojis de forma estratégica (não exagerada, máximo 5-8 no post inteiro)
- Inclua uma chamada para ação (CTA) no final (ex: "O que você acha? Comenta aqui 👇")
- Escreva em português brasileiro, linguagem acessível mas com autoridade
- NÃO use hashtags dentro da legenda — elas vão separadas
- Gere exatamente 15 hashtags relevantes ao post e ao nicho tech/IA/dev
- As hashtags devem misturar: tags de nicho (#inteligenciaartificial), tags médias (#techbrasil) e tags específicas do tema
"""

PROMPT_USUARIO = """Baseado nesta notícia/artigo, crie um post completo para Instagram:

**TÍTULO DA NOTÍCIA:** {title}

**RESUMO:** {summary}

**FONTE:** {url}

**TOM DO POST:** {tom_nome} — {tom_descricao}

---

Responda EXATAMENTE neste formato JSON (sem markdown, só o JSON puro):

{{
  "titulo_interno": "título curto para identificar o rascunho no painel",
  "legenda": "texto completo do post aqui",
  "hashtags": "#hash1 #hash2 #hash3 #hash4 #hash5 #hash6 #hash7 #hash8 #hash9 #hash10 #hash11 #hash12 #hash13 #hash14 #hash15",
  "gancho": "só a primeira linha/frase do post",
  "cta": "só a chamada para ação final"
}}"""


def _generate_mock_post(article: Dict, tom: Dict, index: int) -> Dict:
    """Gera um post mockado quando não há API key (modo desenvolvimento)."""
    return {
        "titulo_interno": f"[MOCK] {article['title'][:60]}...",
        "legenda": f"🤖 MODO DEMO — Configure sua ANTHROPIC_API_KEY no .env\n\n"
                   f"Este é um post de exemplo gerado sem API key.\n\n"
                   f"Notícia base: {article['title']}\n\n"
                   f"Tom: {tom['nome']}\n\n"
                   f"Quando você adicionar sua chave da Claude API, este post será gerado com IA real! 🚀\n\n"
                   f"Configure o arquivo .env com ANTHROPIC_API_KEY=sua_chave_aqui\n\n"
                   f"Quer aprender mais sobre IA? Comenta aqui 👇",
        "hashtags": "#inteligenciaartificial #tecnologia #ia #dev #programacao #techbrasil #machinelearning #python #developer #innovation #startup #code #software #aitools #futuro",
        "gancho": "🤖 MODO DEMO — Configure sua ANTHROPIC_API_KEY no .env",
        "cta": "Quer aprender mais sobre IA? Comenta aqui 👇",
    }


def generate_post(article: Dict, tom: Dict) -> Optional[Dict]:
    """
    Gera um post para Instagram usando Claude API.

    Args:
        article: dict com title, url, summary
        tom: dict com nome e descricao do tom

    Returns:
        dict com titulo_interno, legenda, hashtags, gancho, cta
    """
    if not ANTHROPIC_API_KEY:
        logger.warning("ANTHROPIC_API_KEY não configurada. Usando modo mock.")
        return _generate_mock_post(article, tom, 0)

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        prompt = PROMPT_USUARIO.format(
            title=article["title"],
            summary=article.get("summary", "Sem resumo disponível")[:400],
            url=article.get("url", ""),
            tom_nome=tom["nome"],
            tom_descricao=tom["descricao"],
        )

        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=PROMPT_SISTEMA,
            messages=[{"role": "user", "content": prompt}],
        )

        content = message.content[0].text.strip()

        # Tenta parsear o JSON da resposta
        import json
        # Remove possível markdown code block
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]

        post_data = json.loads(content)
        return post_data

    except Exception as e:
        logger.error(f"Erro ao gerar post com Claude: {e}")
        return None


def generate_daily_batch(articles: List[Dict]) -> List[Dict]:
    """
    Gera os 2 posts diários com tons diferentes.

    Args:
        articles: lista de artigos coletados (usa os 2 primeiros)

    Returns:
        lista com 2 posts gerados
    """
    import random

    batch_id = f"batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    posts = []

    # Seleciona 2 tons diferentes aleatoriamente para variar
    tons_selecionados = random.sample(TONS, min(2, len(TONS)))

    for i in range(2):
        if i >= len(articles):
            logger.warning(f"Artigos insuficientes para gerar post {i+1}")
            break

        article = articles[i]
        tom = tons_selecionados[i]

        logger.info(f"Gerando post {i+1}/2 — Artigo: '{article['title'][:50]}...' | Tom: {tom['nome']}")

        post_data = generate_post(article, tom)

        if post_data:
            posts.append({
                "batch_id": batch_id,
                "title": post_data.get("titulo_interno", article["title"][:100]),
                "caption": post_data.get("legenda", ""),
                "hashtags": post_data.get("hashtags", ""),
                "source_url": article.get("url", ""),
                "source_title": article.get("title", ""),
                "tom": tom["nome"],
                "gancho": post_data.get("gancho", ""),
                "cta": post_data.get("cta", ""),
            })
        else:
            logger.error(f"Falha ao gerar post {i+1}")

    logger.info(f"Batch {batch_id}: {len(posts)} posts gerados com sucesso")
    return posts
