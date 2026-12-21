"""Fetch and rank real RSS articles by interests and saved feedback."""

import logging
from collections import Counter
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree


LOGGER = logging.getLogger(__name__)
FEED_URL = "https://news.google.com/rss/search?q={query}&hl=ru&gl=RU&ceid=RU:ru"
DEFAULT_TOPICS = ("наука", "культура", "технологии")
MAX_ARTICLES = 18


class NewsService:
    """Isolates network fetching so ranking is testable without a network."""

    def __init__(self, timeout: float = 6.0) -> None:
        self.timeout = timeout

    def fetch(self, topics: list[str]) -> list[dict]:
        articles: list[dict] = []
        search_topics = list(dict.fromkeys([*topics, *DEFAULT_TOPICS]))[:6]
        for topic in search_topics:
            url = FEED_URL.format(query=quote(topic))
            try:
                request = Request(url, headers={"User-Agent": "Calendar/1.0"})
                with urlopen(request, timeout=self.timeout) as response:
                    document = ElementTree.fromstring(response.read(500_000))
            except (URLError, TimeoutError, ElementTree.ParseError, OSError) as error:
                LOGGER.warning("News feed unavailable for %s: %s", topic, error)
                continue
            for item in document.findall("./channel/item")[:8]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                source = (item.findtext("source") or "").strip()
                published = (item.findtext("pubDate") or "").strip()
                if title and urlparse(link).scheme == "https":
                    articles.append({
                        "title": title,
                        "url": link,
                        "source": source or "Google News RSS",
                        "published": published,
                        "topic": topic,
                    })
        return articles


def rank_articles(articles: list[dict], interests: list[str],
                  feedback: dict[str, dict]) -> list[dict]:
    """Prefer selected topics and positive feedback, with an explicit reason."""
    topic_scores = Counter()
    for entry in feedback.values():
        topic_scores[entry["topic"].casefold()] += entry["rating"]

    ranked = []
    seen_urls = set()
    selected = {interest.casefold() for interest in interests}
    for article in articles:
        if article["url"] in seen_urls:
            continue
        seen_urls.add(article["url"])
        topic = article["topic"].casefold()
        score = (3 if topic in selected else 0) + topic_scores[topic]
        saved_rating = feedback.get(article["url"], {}).get("rating", 0)
        score += saved_rating * 2
        reasons = []
        if topic in selected:
            reasons.append(f"интерес «{article['topic']}»")
        if topic_scores[topic] > 0:
            reasons.append("положительные оценки этой темы")
        if topic_scores[topic] < 0:
            reasons.append("оценки этой темы понизили её приоритет")
        if saved_rating:
            reasons.append("ваша оценка этой новости")
        if not reasons:
            reasons.append("новость из общей подборки")
        ranked.append({
            **article,
            "rating": saved_rating,
            "score": score,
            "reason": ", ".join(reasons),
        })
    ranked.sort(key=lambda article: article["score"], reverse=True)
    return ranked[:MAX_ARTICLES]


def news_response(articles: list[dict]) -> dict:
    return {
        "articles": articles,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "error": None if articles else
        "Источник новостей недоступен. Попробуйте обновить позже.",
    }
