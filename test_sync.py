"""Test phần phát hiện thay đổi bằng kho giả, không gọi Gemini."""
import pytest

import main
import uploader


class FakeStore:
    def __init__(self):
        self.docs, self.calls, self.broken = {}, [], False

    def list_documents(self, client, store):
        found = {}
        for name, (article_id, content_hash) in self.docs.items():
            found.setdefault(article_id, []).append((name, content_hash))
        return found

    def upload(self, client, store, path, article_id, content_hash):
        if self.broken:
            raise RuntimeError("upload failed")
        self.calls.append("upload")
        self.docs[f"doc-{len(self.calls)}"] = (article_id, content_hash)

    def delete(self, client, name):
        self.calls.append("delete")
        del self.docs[name]


@pytest.fixture
def store(monkeypatch, tmp_path):
    fake = FakeStore()
    monkeypatch.chdir(tmp_path)  # articles/ được ghi vào thư mục tạm
    monkeypatch.setattr(uploader, "get_store", lambda client: "store")
    for name in ("list_documents", "upload", "delete"):
        monkeypatch.setattr(uploader, name, getattr(fake, name))
    return fake


def article(body="<p>v1</p>"):
    return {"id": 1, "title": "Demo", "html_url": "https://example.com/1-Demo", "body": body}


def run(body="<p>v1</p>"):
    return main.sync(None, [article(body)])


def test_added_then_skipped(store):
    assert run() == {"added": 1, "updated": 0, "skipped": 0, "failed": 0}
    assert run() == {"added": 0, "updated": 0, "skipped": 1, "failed": 0}
    assert store.calls == ["upload"]


def test_changed_article_is_uploaded_before_old_copy_is_deleted(store):
    run()
    assert run("<p>v2</p>")["updated"] == 1
    assert store.calls == ["upload", "upload", "delete"]
    assert len(store.docs) == 1


def test_failed_upload_keeps_old_copy(store):
    run()
    store.broken = True
    assert run("<p>v2</p>")["failed"] == 1
    assert len(store.docs) == 1


@pytest.mark.parametrize("words, chunks", [(1, 1), (400, 1), (401, 2), (760, 2), (761, 3)])
def test_chunk_estimate(words, chunks):
    assert uploader.estimate_chunks("word " * words) == chunks
