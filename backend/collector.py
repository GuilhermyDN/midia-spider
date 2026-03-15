"""
Coleta notícias de feeds RSS de tech/IA/Dev.
Retorna os artigos mais recentes e relevantes.
"""

import feedparser
import httpx
from datetime import datetime, timedelta
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

# Feeds RSS de tech/IA/Dev — adicione ou remova conforme seu nicho
RSS_FEEDS = [
    # IA / Machine Learning
    {"url": "https://feeds.feedburner.com/oreilly/radar/atom", "categoria": "Tech"},
    {"url": "https://openai.com/blog/rss.xml", "categoria": "IA"},
    {"url": "https://blog.google/technology/ai/rss/", "categoria": "IA"},
    {"url": "https://huggingface.co/blog/feed.xml", "categoria": "IA/ML"},
    # Dev / Programação
    {"url": "https://dev.to/feed", "categoria": "Dev"},
    {"url": "https://feeds.feedburner.com/TheDailyWtf", "categoria": "Dev"},
    {"url": "https://css-tricks.com/feed/", "categoria": "Dev"},
    # Tech geral
    {"url": "https://techcrunch.com/feed/", "categoria": "Tech"},
    {"url": "https://www.theverge.com/rss/index.xml", "categoria": "Tech"},
    {"url": "https://feeds.arstechnica.com/arstechnica/technology-lab", "categoria": "Tech"},
    {"url": "https://feeds.wired.com/wired/index", "categoria": "Tech"},
    # Produto / Startups
    {"url": "https://news.ycombinator.com/rss", "categoria": "Startup"},
]

# Palavras-chave do nicho para filtrar os artigos
KEYWORDS_NICHO = [
    "ai", "artificial intelligence", "inteligência artificial", "machine learning",
    "deep learning", "llm", "gpt", "claude", "gemini", "openai", "anthropic",
    "python", "javascript", "typescript", "react", "api", "developer",
    "programming", "software", "startup", "tech", "github", "open source",
    "automation", "model", "neural", "chatbot", "agent", "tool", "framework",
    "code", "coding", "data", "cloud", "devops", "kubernetes", "docker",
]


def _score_article(article: Dict) -> int:
    """Pontua o artigo por relevância ao nicho tech/IA/dev."""
    score = 0
    texto = (article.get("title", "") + " " + article.get("summary", "")).lower()
    for kw in KEYWORDS_NICHO:
        if kw in texto:
            score += 1
    return score


def _parse_date(entry) -> datetime:
    """Tenta extrair a data do entry do feedparser."""
    try:
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            return datetime(*entry.published_parsed[:6])
        if hasattr(entry, "updated_parsed") and entry.updated_parsed:
            return datetime(*entry.updated_parsed[:6])
    except Exception:
        pass
    return datetime.utcnow()


def fetch_articles(limit: int = 20) -> List[Dict]:
    """
    Busca artigos dos feeds RSS, filtra por nicho e retorna os mais relevantes.

    Returns:
        Lista de dicts com: title, url, summary, categoria, score, published_at
    """
    articles = []
    cutoff = datetime.utcnow() - timedelta(days=3)  # só artigos dos últimos 3 dias

    for feed_info in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_info["url"])
            for entry in feed.entries[:10]:  # pega até 10 por feed
                pub_date = _parse_date(entry)
                if pub_date < cutoff:
                    continue

                article = {
                    "title": entry.get("title", "Sem título"),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", entry.get("description", ""))[:500],
                    "categoria": feed_info["categoria"],
                    "published_at": pub_date,
                    "score": 0,
                }
                article["score"] = _score_article(article)
                if article["score"] > 0:
                    articles.append(article)

        except Exception as e:
            logger.warning(f"Erro ao coletar {feed_info['url']}: {e}")

    # Ordena por score (relevância) e depois por data
    articles.sort(key=lambda x: (x["score"], x["published_at"]), reverse=True)

    logger.info(f"Coletados {len(articles)} artigos relevantes de {len(RSS_FEEDS)} feeds")
    return articles[:limit]


def get_top_articles_for_posts(n: int = 4) -> List[Dict]:
    """
    Retorna os N artigos mais relevantes para gerar posts.
    Usa 2 por post, então para 2 posts precisa de pelo menos 4 artigos distintos.
    """
    articles = fetch_articles(limit=20)
    # Remove duplicatas por URL
    seen_urls = set()
    unique = []
    for a in articles:
        if a["url"] not in seen_urls:
            seen_urls.add(a["url"])
            unique.append(a)
        if len(unique) >= n:
            break

    # Se não tiver artigos suficientes nos últimos 3 dias, busca mais antigos
    if len(unique) < n:
        logger.warning(f"Poucos artigos encontrados ({len(unique)}). Considere adicionar mais feeds.")

    return unique
