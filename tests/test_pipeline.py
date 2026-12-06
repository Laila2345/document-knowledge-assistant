from rag.pipeline import RagPipeline
from rag.vector_store import VectorStore

from .conftest import DIM, POLICY, FakeEmbedder


def test_ingest_and_list(pipeline):
    count = pipeline.ingest("policy.md", POLICY.encode())
    assert count >= 1
    assert pipeline.documents() == {"policy.md": count}


def test_retrieval_finds_the_right_passage(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    sources = pipeline.retrieve("How many days per week can employees work remotely?")
    assert sources and "two days per week" in sources[0].excerpt
    assert sources[0].number == 1 and sources[0].document == "policy.md"


def test_answer_without_llm_cites_best_passage(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    answer = pipeline.ask("What is the monthly internet allowance?")
    assert answer.mode == "extractive"
    assert "[1]" in answer.answer and "20 euros" in answer.answer


def test_unknown_question_returns_no_sources(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    answer = pipeline.ask("zebra quantum volcano")
    assert answer.sources == []


def test_reupload_replaces_document(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    pipeline.ingest("policy.md", POLICY.encode())
    assert list(pipeline.documents()) == ["policy.md"]
    assert len(pipeline.store.chunks) == pipeline.store.index.ntotal


def test_delete_document(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    pipeline.ingest("other.txt", b"Holidays: employees have 25 days of paid leave per year.")
    assert pipeline.delete("policy.md") > 0
    assert list(pipeline.documents()) == ["other.txt"]
    assert "paid leave" in pipeline.ask("How many days of paid leave?").answer


def test_index_is_persisted(settings):
    first = RagPipeline(settings, FakeEmbedder(), DIM)
    first.ingest("policy.md", POLICY.encode())
    reloaded = VectorStore.load_or_create(DIM, settings.data_dir)
    assert reloaded.index.ntotal == len(first.store.chunks)
    assert reloaded.documents() == first.documents()


def test_greeting_gets_a_helpful_reply_without_search(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    for text in ["bonjour", "Salut !", "merci beaucoup", "Hello"]:
        answer = pipeline.ask(text)
        assert answer.mode == "info" and answer.sources == []
        assert "Bonjour" in answer.answer


def test_not_found_message_is_in_french(pipeline):
    pipeline.ingest("policy.md", POLICY.encode())
    assert "Je n'ai pas trouvé" in pipeline.ask("zebra quantum volcano").answer
