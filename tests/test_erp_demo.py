from fastapi.testclient import TestClient

from api.main import ERP_DEMO_DIR, ERP_GUIDE, app, get_feedback_store, get_pipeline
from rag.evaluation import evaluate, format_report, load_cases
from rag.feedback import FeedbackStore


def test_feedback_store_stats(tmp_path):
    store = FeedbackStore(tmp_path / "feedback.jsonl")
    assert store.stats()["satisfaction"] is None
    store.add("Q1", "A1", True)
    store.add("Q2", "A2", False, comment="réponse incomplète")
    stats = store.stats()
    assert (stats["total"], stats["positive"], stats["negative"]) == (2, 1, 1)
    assert stats["satisfaction"] == 0.5
    assert stats["to_review"] == [{"question": "Q2", "comment": "réponse incomplète"}]


def test_evaluation_on_erp_guide(pipeline):
    pipeline.ingest(ERP_GUIDE.name, ERP_GUIDE.read_bytes())
    report = evaluate(pipeline, load_cases(ERP_DEMO_DIR / "evaluation.json"), k=4)
    assert report["questions"] == 14
    assert 0 <= report["mrr"] <= report["hit_rate"] <= 1
    assert report["hit_rate"] >= 0.5  # even the simple test embedder finds most passages
    assert "Hit rate@4" in format_report(report)


def test_demo_faq_and_feedback_routes(pipeline, tmp_path):
    store = FeedbackStore(tmp_path / "feedback.jsonl")
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    app.dependency_overrides[get_feedback_store] = lambda: store
    client = TestClient(app)

    assert client.post("/demo/erp").status_code == 201
    assert ERP_GUIDE.name in [d["name"] for d in client.get("/documents").json()["documents"]]

    questions = client.get("/faq").json()["questions"]
    assert len(questions) >= 5

    answer = client.post("/ask", json={"question": "Qui doit approuver une commande de plus de 50 000 MAD ?"}).json()
    assert answer["sources"]

    feedback = {"question": questions[0], "answer": answer["answer"], "helpful": False, "comment": "trop long"}
    assert client.post("/feedback", json=feedback).status_code == 201
    assert client.get("/feedback/stats").json()["negative"] == 1
    app.dependency_overrides.clear()
