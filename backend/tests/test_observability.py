from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from app.core import observability
def test_observe_when_langfuse_disabled(monkeypatch):
    monkeypatch.setattr(observability, "langfuse_client", None)
    with observability.observe(
        name="test-operation",
        as_type="span",
        model="test-model",
    ) as observation:
        assert observation is None
def test_observe_success(monkeypatch):
    captured = {}
    mock_observation = SimpleNamespace(
        update=lambda **kwargs: captured.update(kwargs)
    )
    @contextmanager
    def mock_context(**kwargs):
        captured["observation_args"] = kwargs
        yield mock_observation
    mock_client = SimpleNamespace(
        start_as_current_observation=mock_context
    )
    monkeypatch.setattr(observability, "langfuse_client", mock_client)
    with observability.observe(
        name="test-generation",
        as_type="generation",
        model="test-model",
        metadata={"operation": "test"},
    ) as observation:
        observability.update_observation(
            observation,
            output={"character_count": 25},
        )
    assert captured["observation_args"]["name"] == "test-generation"
    assert captured["observation_args"]["as_type"] == "generation"
    assert captured["observation_args"]["model"] == "test-model"
    assert captured["output"] == {"character_count": 25}
def test_observation_failure_does_not_interrupt_operation(monkeypatch):
    def failing_observation(**kwargs):
        raise RuntimeError("Langfuse unavailable")
    mock_client = SimpleNamespace(
        start_as_current_observation=failing_observation
    )
    monkeypatch.setattr(observability, "langfuse_client", mock_client)
    with observability.observe(
        name="test-operation",
        as_type="span",
        model="test-model",
    ) as observation:
        assert observation is None
def test_operation_exception_propagates(monkeypatch):
    @contextmanager
    def mock_context(**kwargs):
        yield SimpleNamespace(update=lambda **kwargs: None)
    mock_client = SimpleNamespace(
        start_as_current_observation=mock_context
    )
    monkeypatch.setattr(observability, "langfuse_client", mock_client)
    with pytest.raises(ValueError, match="operation failed"):
        with observability.observe(
            name="test-operation",
            as_type="span",
            model="test-model",
        ):
            raise ValueError("operation failed")
def test_update_observation_failure_is_non_fatal():
    class FailingObservation:
        def update(self, **kwargs):
            raise RuntimeError("Langfuse update failed")
    observability.update_observation(
        FailingObservation(),
        output={"status": "success"},
    )
def test_extract_gemini_usage_complete_metadata():
    usage = SimpleNamespace(
        prompt_token_count=100,
        response_token_count=50,
        total_token_count=150,
    )
    result = observability.extract_gemini_usage(usage)
    assert result == {
        "input": 100,
        "output": 50,
        "total": 150,
    }
def test_extract_gemini_usage_missing_metadata():
    assert observability.extract_gemini_usage(None) == {}
def test_extract_gemini_usage_partial_metadata():
    usage = SimpleNamespace(
        prompt_token_count=100,
        response_token_count=None,
        total_token_count=100,
    )
    result = observability.extract_gemini_usage(usage)
    assert result == {
        "input": 100,
        "total": 100,
    }
def test_extract_gemini_usage_ignores_negative_values():
    usage = SimpleNamespace(
        prompt_token_count=-1,
        response_token_count=20,
        total_token_count=-1,
    )
    result = observability.extract_gemini_usage(usage)
    assert result == {"output": 20}
