import uuid

import pytest

BASE = "/api/v1/documents"
PDF = {"filename": "paper.pdf", "content_type": "application/pdf", "file_size": 1024}


def create_document(client, headers, payload=PDF) -> dict:
    response = client.post(BASE, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_get_list_delete(client, alice):
    doc = create_document(client, alice)
    assert doc["status"] == "pending"
    assert doc["filename"] == "paper.pdf"

    assert client.get(f"{BASE}/{doc['id']}", headers=alice).json() == doc
    assert [d["id"] for d in client.get(BASE, headers=alice).json()] == [doc["id"]]

    assert client.delete(f"{BASE}/{doc['id']}", headers=alice).status_code == 204
    assert client.get(f"{BASE}/{doc['id']}", headers=alice).status_code == 404
    assert client.get(BASE, headers=alice).json() == []


@pytest.mark.parametrize(
    "filename,content_type",
    [
        ("notes.txt", "text/plain"),
        ("report.DOCX", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("Paper.PDF", "Application/PDF"),
    ],
)
def test_supported_types_accepted(client, alice, filename, content_type):
    create_document(client, alice, {"filename": filename, "content_type": content_type, "file_size": 10})


@pytest.mark.parametrize(
    "payload",
    [
        {**PDF, "content_type": "image/png", "filename": "img.png"},
        {**PDF, "filename": "paper.txt"},  # extension does not match type
        {**PDF, "filename": "../../etc/passwd.pdf"},
        {**PDF, "filename": "dir\\file.pdf"},
        {**PDF, "filename": "   "},
        {**PDF, "file_size": 0},
        {**PDF, "file_size": -5},
        {"filename": "paper.pdf"},
    ],
)
def test_invalid_metadata_rejected(client, alice, payload):
    response = client.post(BASE, json=payload, headers=alice)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_oversized_document_rejected(client, alice):
    from app.core.config import get_settings

    too_big = get_settings().max_document_size_bytes + 1
    response = client.post(BASE, json={**PDF, "file_size": too_big}, headers=alice)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "document_too_large"


@pytest.mark.parametrize(
    "method,suffix,body",
    [("post", "", PDF), ("get", "", None), ("get", "/{id}", None), ("delete", "/{id}", None)],
)
def test_document_endpoints_require_auth(client, method, suffix, body):
    url = BASE + suffix.format(id=uuid.uuid4())
    kwargs = {"json": body} if body is not None else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401


def test_users_cannot_access_each_others_documents(client, alice, bob):
    doc = create_document(client, alice)
    assert client.get(BASE, headers=bob).json() == []
    assert client.get(f"{BASE}/{doc['id']}", headers=bob).status_code == 404
    assert client.delete(f"{BASE}/{doc['id']}", headers=bob).status_code == 404
    assert client.get(f"{BASE}/{doc['id']}", headers=alice).status_code == 200
