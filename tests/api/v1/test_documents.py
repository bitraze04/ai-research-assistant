"""Uploading and managing documents through the API."""

import io
import uuid

import pytest

from app.application.services.ingestion_service import INTERRUPTED_MESSAGE, fail_interrupted_documents
from app.core.Config import get_settings
from app.domain.entities.document import Document
from app.domain.enum.document_status import DocumentStatus
from app.infrastructure.persistence.document_repository import DocumentRepository
from tests.files import make_docx, make_pdf, make_zip

BASE = "/api/v1/documents"


def post_file(client, headers, name="notes.txt", data=b"Refunds are accepted within 30 days.", claimed="text/plain"):
    return client.post(f"{BASE}/upload", files={"file": (name, data, claimed)}, headers=headers)


def upload(client, headers, *args, **kwargs) -> dict:
    """Upload and return the document as it is after processing."""
    response = post_file(client, headers, *args, **kwargs)
    assert response.status_code == 201, response.text
    return client.get(f"{BASE}/{response.json()['id']}", headers=headers).json()


def stored_files(storage) -> list:
    return [p for p in storage.root.rglob("*") if p.is_file()]


def test_upload_process_download_delete(client, alice, storage):
    data = make_pdf(["The launch code name is Bluebird.", "Page two."])
    response = post_file(client, alice, "Plan.pdf", data, "application/pdf")
    assert response.status_code == 201
    assert response.json()["status"] == "pending"

    doc = client.get(f"{BASE}/{response.json()['id']}", headers=alice).json()
    assert (doc["status"], doc["page_count"], doc["file_size"]) == ("ready", 2, len(data))
    assert doc["chunk_count"] >= 1 and doc["processed_at"] and doc["error_message"] is None
    assert [d["id"] for d in client.get(BASE, headers=alice).json()] == [doc["id"]]

    download = client.get(f"{BASE}/{doc['id']}/file", headers=alice)
    assert download.content == data
    assert download.headers["content-disposition"].startswith("attachment")
    assert download.headers["x-content-type-options"] == "nosniff"

    assert len(stored_files(storage)) == 1
    assert client.delete(f"{BASE}/{doc['id']}", headers=alice).status_code == 204
    assert client.get(f"{BASE}/{doc['id']}", headers=alice).status_code == 404
    assert stored_files(storage) == []


@pytest.mark.parametrize(
    "name,data,content_type",
    [
        ("notes.TXT", b"hello world", "text/plain"),
        ("readme.md", b"# Title\n\nhello", "text/markdown"),
        ("utf16.txt", "hello wörld".encode("utf-16"), "text/plain"),
        ("old.txt", "caf\xe9 prices".encode("cp1252"), "text/plain"),
        ("a.docx", make_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("a.pdf", make_pdf(["hello"]), "application/pdf"),
    ],
)
def test_type_comes_from_contents_not_the_browser(client, alice, name, data, content_type):
    doc = upload(client, alice, name, data, claimed="application/octet-stream")
    assert (doc["content_type"], doc["status"]) == (content_type, "ready")


@pytest.mark.parametrize(
    "name,data",
    [
        ("image.png", b"\x89PNG\r\n"),
        ("noextension", b"hello"),
        ("fake.pdf", b"just text"),
        ("fake.docx", make_zip({"other.txt": b"x"})),
        ("program.txt", b"MZ\x00\x00binary"),
        ("pdf-as.txt", make_pdf(["hello"])),
        ("broken.docx", b"PK\x03\x04 not a zip"),
    ],
)
def test_wrong_types_rejected(client, alice, storage, name, data):
    response = post_file(client, alice, name, data)
    assert response.status_code == 415, response.text
    assert response.json()["error"]["code"] == "unsupported_document"
    assert client.get(BASE, headers=alice).json() == []
    assert stored_files(storage) == []


def test_zip_bomb_rejected(client, alice, monkeypatch):
    monkeypatch.setattr("app.application.rag.parsing.MAX_DOCX_UNCOMPRESSED_BYTES", 1_000_000)
    bomb = make_zip({"word/document.xml": b"0" * 5_000_000})
    assert len(bomb) < 10_000
    response = post_file(client, alice, "bomb.docx", bomb)
    assert response.status_code == 415
    assert "too large" in response.json()["error"]["message"]


def test_empty_and_unnamed_files_rejected(client, alice):
    assert post_file(client, alice, data=b"").json()["error"]["code"] == "invalid_document"
    assert post_file(client, alice, name="x" * 260 + ".txt").status_code == 422
    assert client.post(f"{BASE}/upload", headers=alice).json()["error"]["code"] == "validation_error"


def test_filename_is_display_only(client, alice, storage):
    doc = upload(client, alice, "../../etc/passwd.txt")
    assert doc["filename"] == "passwd.txt"
    (path,) = stored_files(storage)
    assert path.is_relative_to(storage.root) and "passwd" not in str(path)


def test_oversized_file_rejected(client, alice, storage, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_document_size_bytes", 1000)
    response = post_file(client, alice, data=b"a" * 1001)
    assert (response.status_code, response.json()["error"]["code"]) == (413, "document_too_large")
    assert stored_files(storage) == []


def test_huge_request_stopped_while_arriving(client, alice):
    limit = get_settings().max_document_size_bytes

    def body():
        yield b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.txt"\r\n\r\n'
        for _ in range(limit // 1_000_000 + 2):
            yield b"a" * 1_000_000
        yield b"\r\n--b--\r\n"

    headers = {**alice, "Content-Type": "multipart/form-data; boundary=b"}
    response = client.post(f"{BASE}/upload", content=body(), headers=headers)
    assert (response.status_code, response.json()["error"]["code"]) == (413, "document_too_large")


def test_duplicate_rejected_per_user(client, alice, bob, storage):
    upload(client, alice, "first.txt")
    response = post_file(client, alice, "second.txt")
    assert (response.status_code, response.json()["error"]["code"]) == (409, "duplicate_document")
    assert "first.txt" in response.json()["error"]["message"]
    upload(client, bob, "mine.txt")  # another user may have the same file
    assert len(stored_files(storage)) == 2


@pytest.mark.parametrize(
    "name,data,message",
    [
        ("scan.pdf", make_pdf([""]), "Scanned PDFs"),
        ("broken.pdf", b"%PDF-1.4 garbage", "damaged"),
        ("blank.txt", b"  \n\n ", "no text"),
    ],
)
def test_unreadable_documents_fail_with_a_reason(client, alice, name, data, message):
    doc = upload(client, alice, name, data)
    assert doc["status"] == "failed"
    assert message in doc["error_message"]


def test_page_limit(client, alice, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_document_pages", 1)
    assert "limit is 1" in upload(client, alice, "a.pdf", make_pdf(["one", "two"]))["error_message"]


def test_reprocess_after_failure(client, alice, embedder, session_factory):
    embedder.fail = True
    doc = upload(client, alice)
    assert (doc["status"], doc["error_message"]) == ("failed", "Embedding is down.")

    embedder.fail = False
    response = client.post(f"{BASE}/{doc['id']}/reprocess", headers=alice)
    assert (response.status_code, response.json()["status"]) == (202, "pending")
    doc = client.get(f"{BASE}/{doc['id']}", headers=alice).json()
    assert (doc["status"], doc["error_message"], doc["chunk_count"]) == ("ready", None, 1)

    # Not while it is being processed.
    with session_factory() as db:
        db.get(Document, uuid.UUID(doc["id"])).status = DocumentStatus.PROCESSING
        db.commit()
    assert client.post(f"{BASE}/{doc['id']}/reprocess", headers=alice).status_code == 409


def test_unexpected_errors_are_hidden(client, alice, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("app.application.services.ingestion_service.chunk_blocks", boom)
    doc = upload(client, alice)
    assert doc["status"] == "failed" and "secret" not in doc["error_message"]


def test_interrupted_documents_are_failed_at_startup(client, alice, session_factory):
    done = upload(client, alice, "done.txt")
    stuck = upload(client, alice, "stuck.txt", b"something else")
    with session_factory() as db:
        db.get(Document, uuid.UUID(stuck["id"])).status = DocumentStatus.PROCESSING
        db.commit()
        assert fail_interrupted_documents(db, DocumentRepository(db)) == 1
    assert client.get(f"{BASE}/{stuck['id']}", headers=alice).json()["error_message"] == INTERRUPTED_MESSAGE
    assert client.get(f"{BASE}/{done['id']}", headers=alice).json()["status"] == "ready"


@pytest.mark.parametrize(
    "method,suffix",
    [
        ("post", "/upload"), ("get", ""), ("get", "/{id}"), ("get", "/{id}/file"), ("post", "/{id}/reprocess"),
        ("delete", "/{id}"),
    ],
)
def test_document_endpoints_require_auth(client, method, suffix):
    kwargs = {"files": {"file": ("a.txt", io.BytesIO(b"x"))}} if suffix == "/upload" else {}
    assert getattr(client, method)(BASE + suffix.format(id=uuid.uuid4()), **kwargs).status_code == 401


def test_users_cannot_access_each_others_documents(client, alice, bob):
    url = f"{BASE}/{upload(client, alice)['id']}"
    assert client.get(BASE, headers=bob).json() == []
    assert client.get(url, headers=bob).status_code == 404
    assert client.get(f"{url}/file", headers=bob).status_code == 404
    assert client.post(f"{url}/reprocess", headers=bob).status_code == 404
    assert client.delete(url, headers=bob).status_code == 404
    assert client.get(url, headers=alice).status_code == 200
