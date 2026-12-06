"""Streamlit interface test: the real UI script runs against the real API (with the test embedder)."""

from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from api.main import app, get_feedback_store, get_pipeline
from rag.feedback import FeedbackStore

UI_SCRIPT = str(Path(__file__).resolve().parents[1] / "ui" / "app.py")


@pytest.fixture
def ui(pipeline, tmp_path, monkeypatch):
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    app.dependency_overrides[get_feedback_store] = lambda: FeedbackStore(tmp_path / "feedback.jsonl")
    client = TestClient(app)
    # Every HTTP call made by the interface goes to the FastAPI app instead of the network.
    monkeypatch.setattr(requests, "request", lambda method, url, **kw: client.request(method, url, **kw))
    at = AppTest.from_file(UI_SCRIPT, default_timeout=30)
    yield at
    app.dependency_overrides.clear()


def texts(at):
    return " ".join(str(m.value) for m in at.markdown)


def test_ui_demo_faq_and_feedback(ui):
    at = ui.run()
    assert not at.exception
    assert any("Aucun document indexé" in str(i.value) for i in at.info)

    demo = next(b for b in at.button if b.label.startswith("🏭"))
    demo.click().run()
    assert not at.exception
    assert "guide-utilisateur-nova-erp.md" in texts(at)

    # Clicking a frequent question asks it and shows an answer with its sources.
    at.button(key="faq-1").click().run()
    assert not at.exception
    assert "Comment créer une commande fournisseur ?" in texts(at)
    assert "Nouvelle commande" in texts(at)
    assert at.expander, "the answer should list its sources"

    # Thumbs up is recorded and shown in the satisfaction metric.
    at.button(key="up-1").click().run()
    assert not at.exception
    assert at.metric[0].value == "100%"


def test_ui_free_question(ui):
    at = ui.run()
    next(b for b in at.button if b.label.startswith("🏭")).click().run()
    at.chat_input[0].set_value("Comment corriger une facture déjà validée ?").run()
    assert not at.exception
    assert "avoir" in texts(at).lower()


def test_online_entry_point_runs_the_api_in_process(pipeline, tmp_path, monkeypatch):
    """Streamlit Community Cloud entry point: no API server, the demo guide is indexed at startup."""
    monkeypatch.setenv("EMBEDDED_API", "1")
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    app.dependency_overrides[get_feedback_store] = lambda: FeedbackStore(tmp_path / "feedback.jsonl")
    entry = str(Path(__file__).resolve().parents[1] / "deploy" / "streamlit" / "streamlit_app.py")
    at = AppTest.from_file(entry, default_timeout=30).run()
    assert not at.exception
    assert "guide-utilisateur-nova-erp.md" in texts(at)
    at.chat_input[0].set_value("Comment corriger une facture déjà validée ?").run()
    assert "avoir" in texts(at).lower()
    app.dependency_overrides.clear()
