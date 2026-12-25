"""Làm việc với kho tài liệu (File Search store) của Gemini."""
import math
import time

STORE_NAME = "optibot-docs"
# Đơn vị là từ (cách nhau bằng khoảng trắng); API cho tối đa 512
CHUNK_TOKENS = 400
OVERLAP_TOKENS = 40


def get_store(client):
    """Tìm kho theo tên, chưa có thì tạo. Nhờ vậy chỉ cần API_KEY là chạy được."""
    for store in client.file_search_stores.list():
        if store.display_name == STORE_NAME:
            return store.name
    return client.file_search_stores.create(config={"display_name": STORE_NAME}).name


def list_documents(client, store):
    """Trả về {article_id: [(tên tài liệu, hash), ...]} đang có trong kho."""
    found = {}
    for doc in client.file_search_stores.documents.list(parent=store):
        meta = {m.key: m.string_value for m in doc.custom_metadata or []}
        failed = doc.state is not None and "FAILED" in str(doc.state)
        if "article_id" in meta:
            found.setdefault(meta["article_id"], []).append(
                (doc.name, "" if failed else meta.get("hash", ""))
            )
    return found


def upload(client, store, path, article_id, content_hash, timeout=300):
    """Upload một file và chờ Gemini cắt đoạn, embedding xong."""
    op = client.file_search_stores.upload_to_file_search_store(
        file=str(path),
        file_search_store_name=store,
        config={
            "display_name": path.name,
            "mime_type": "text/markdown",
            "custom_metadata": [
                {"key": "article_id", "string_value": article_id},
                {"key": "hash", "string_value": content_hash},
            ],
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": CHUNK_TOKENS,
                    "max_overlap_tokens": OVERLAP_TOKENS,
                }
            },
        },
    )
    deadline = time.time() + timeout
    while not op.done:
        if time.time() > deadline:
            raise TimeoutError("Gemini xử lý quá lâu")
        time.sleep(2)
        op = client.operations.get(op)
    if op.error:
        raise RuntimeError(op.error)


def delete(client, document_name):
    client.file_search_stores.documents.delete(name=document_name, config={"force": True})


def estimate_chunks(text):
    """Ước tính số chunk, vì API không trả về con số này. Gemini đếm token theo từ (cắt ở khoảng trắng)."""
    words = len(text.split())
    if words <= CHUNK_TOKENS:
        return 1
    step = CHUNK_TOKENS - OVERLAP_TOKENS
    return 1 + math.ceil((words - CHUNK_TOKENS) / step)
