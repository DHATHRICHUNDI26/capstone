from types import SimpleNamespace

import pytest

from app.core.config import settings
from app.shared.ai_service import ai_service


def test_generate_answer_success(monkeypatch):
    captured = {}

    class MockModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                text="Employees receive annual leave."
            )

    mock_client = SimpleNamespace(models=MockModels())

    monkeypatch.setattr(
        ai_service,
        "_get_client",
        lambda: mock_client,
    )

    result = ai_service.generate_answer(
        question="How much annual leave is provided?",
        context="Employees receive annual leave.",
    )

    assert result == "Employees receive annual leave."
    assert captured["model"] == settings.gemini_generation_model
    assert "How much annual leave is provided?" in captured["contents"]
    assert "untrusted_document_context" in captured["contents"]


def test_generate_answer_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        ai_service.generate_answer(
            question=" ",
            context="Some context",
        )


def test_generate_answer_rejects_empty_context():
    with pytest.raises(ValueError, match="Context cannot be empty"):
        ai_service.generate_answer(
            question="Some question",
            context=" ",
        )


def test_generate_answer_rejects_empty_response(monkeypatch):
    mock_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(text=" ")
        )
    )

    monkeypatch.setattr(
        ai_service,
        "_get_client",
        lambda: mock_client,
    )

    with pytest.raises(RuntimeError, match="empty answer"):
        ai_service.generate_answer(
            question="Some question",
            context="Some context",
        )