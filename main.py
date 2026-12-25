"""Chạy mỗi ngày: lấy bài, tìm bài mới hoặc đã sửa, chỉ upload phần đó."""
import hashlib
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

import scraper
import uploader

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
for name in ("httpx", "httpx2"):
    logging.getLogger(name).setLevel(logging.WARNING)
log = logging.getLogger("optibot")

OUTPUT_DIR = Path("articles")


def sync(client, articles):
    OUTPUT_DIR.mkdir(exist_ok=True)
    store = uploader.get_store(client)
    existing = uploader.list_documents(client, store)
    counts = {"added": 0, "updated": 0, "skipped": 0, "failed": 0}
    chunks = 0

    for article in articles:
        article_id = str(article["id"])
        text = scraper.to_markdown(article)
        path = OUTPUT_DIR / f"{scraper.make_slug(article)}.md"
        path.write_text(text, encoding="utf-8")

        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        docs = existing.get(article_id, [])
        outdated = [name for name, old_hash in docs if old_hash != content_hash]
        unchanged = len(outdated) < len(docs)

        try:
            if not unchanged:
                uploader.upload(client, store, path, article_id, content_hash)
                chunks += uploader.estimate_chunks(text)
                status = "updated" if docs else "added"
                counts[status] += 1
                log.info("%s: %s", status, path.name)
            else:
                counts["skipped"] += 1
            # Xóa bản cũ SAU khi bản mới đã lên, để bot không lúc nào bị thiếu bài
            for name in outdated:
                uploader.delete(client, name)
        except Exception as err:
            counts["failed"] += 1
            log.error("failed: %s (%s)", path.name, err)

    log.info("files embedded=%d, chunks embedded~%d (estimated)", counts["added"] + counts["updated"], chunks)
    log.info("added=%(added)d updated=%(updated)d skipped=%(skipped)d failed=%(failed)d", counts)
    return counts


def main():
    load_dotenv()
    api_key = os.environ.get("API_KEY")
    if not api_key:
        log.error("Thiếu API_KEY")
        return 1

    articles = scraper.fetch_articles(limit=int(os.environ.get("MAX_ARTICLES") or 0))
    log.info("scraped=%d", len(articles))
    counts = sync(genai.Client(api_key=api_key), articles)
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
