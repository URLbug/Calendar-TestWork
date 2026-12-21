"""News ranking is driven by interests and explicit feedback."""

import unittest
from contextlib import nullcontext
from io import BytesIO
from unittest.mock import patch

from backend.news import NewsService, rank_articles


class NewsRankingTests(unittest.TestCase):
    def test_interests_and_feedback_change_order_and_reason(self):
        articles = [
            {"url": "https://example.org/a", "title": "A", "topic": "наука"},
            {"url": "https://example.org/b", "title": "B", "topic": "спорт"},
        ]
        initial = rank_articles(articles, ["наука"], {})
        self.assertEqual(initial[0]["topic"], "наука")
        adapted = rank_articles(articles, ["наука"], {
            "https://example.org/b": {"topic": "спорт", "rating": 1},
            "https://example.org/a": {"topic": "наука", "rating": -1},
        })
        self.assertEqual(adapted[0]["topic"], "спорт")
        self.assertIn("оценк", adapted[0]["reason"])

    def test_duplicate_article_is_only_shown_once(self):
        article = {"url": "https://example.org/a", "title": "A",
                   "topic": "наука"}
        self.assertEqual(len(rank_articles([article, article], [], {})), 1)

    @patch("backend.news.urlopen")
    def test_fetch_parses_real_feed_fields(self, open_feed):
        xml = (
            "<rss><channel><item><title>Новая статья</title>"
            "<link>https://example.org/story</link>"
            "<source>Пример СМИ</source>"
            "<pubDate>Mon, 21 Dec 2026 10:00:00 GMT</pubDate>"
            "</item></channel></rss>"
        ).encode()
        open_feed.side_effect = lambda *args, **kwargs: nullcontext(BytesIO(xml))
        articles = NewsService().fetch(["наука"])
        self.assertGreaterEqual(len(articles), 1)
        self.assertEqual(articles[0]["source"], "Пример СМИ")
        self.assertEqual(articles[0]["url"], "https://example.org/story")
        self.assertIn("культура", {article["topic"] for article in articles})
