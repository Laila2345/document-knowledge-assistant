from fastapi.testclient import TestClient

from api.main import app, get_pipeline

from .conftest import POLICY


def make_client(pipeline):
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    return TestClient(app)


def test_health():
    assert TestClient(app).get("/health").json()["status"] == "ok"


def test_upload_ask_delete(pipeline):
    client = make_client(pipeline)

    response = client.post("/documents", files={"file": ("policy.md", POLICY.encode(), "text/markdown")})
    assert response.status_code == 201 and response.json()["chunks"] >= 1

    assert client.get("/documents").json()["documents"][0]["name"] == "policy.md"

    answer = client.post("/ask", json={"question": "Who approves remote work requests?"}).json()
    assert answer["sources"] and "manager" in answer["answer"]

    assert client.delete("/documents/policy.md").status_code == 200
    assert client.delete("/documents/policy.md").status_code == 404
    app.dependency_overrides.clear()


def test_rejects_unsupported_file(pipeline):
    client = make_client(pipeline)
    response = client.post("/documents", files={"file": ("photo.png", b"\x89PNG", "image/png")})
    assert response.status_code == 400
    app.dependency_overrides.clear()


def test_ask_without_documents(pipeline):
    client = make_client(pipeline)
    assert client.post("/ask", json={"question": "Anything?"}).status_code == 400
    app.dependency_overrides.clear()
