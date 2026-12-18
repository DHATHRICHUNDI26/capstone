from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

import app.services.workflow_agent as agent


@pytest.fixture
def setup_agent(monkeypatch):
    """Prepare a fully mocked Gemini workflow agent."""
    user = SimpleNamespace(id="employee-1", role="Employee")
    db = MagicMock()
    request = MagicMock()
    client = MagicMock()
    monkeypatch.setattr(agent.ai_service, "_get_client", lambda: client)
    executed_tools = []
    def execute_tool(**kwargs):
        executed_tools.append(kwargs)
        return {"success": True, "message": "Proposal created"}
    monkeypatch.setattr(
        agent, "execute_workflow_tool", execute_tool
    )
    monkeypatch.setattr(
        agent, "observe",
        lambda **kwargs: nullcontext(None)
    )
    monkeypatch.setattr(
        agent, "update_observation", MagicMock()
    )
    class FakeTypes:
        class Content:
            def __init__(self, role, parts):
                self.role = role
                self.parts = parts
        class Part:
            def __init__(
                self, text=None,
                function_call=None,
                function_response=None
            ):
                self.text = text
                self.function_call = function_call
                self.function_response = function_response
        class FunctionResponse:
            def __init__(self, id, name, response):
                self.id = id
                self.name = name
                self.response = response
        class GenerateContentConfig:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)
        class AutomaticFunctionCallingConfig:
            def __init__(self, disable=False):
                self.disable = disable
    monkeypatch.setattr(agent, "types", FakeTypes)
    monkeypatch.setattr(
        agent.settings, "gemini_generation_model",
        "gemini-3.5-flash-lite"
    )
    return SimpleNamespace(
        user=user,
        db=db,
        request=request,
        client=client,
        executed_tools=executed_tools,
    )
def make_response(parts, text=None):
    content = SimpleNamespace(parts=parts)
    candidate = SimpleNamespace(content=content)
    return SimpleNamespace(
        candidates=[candidate],
        text=text,
    )
def make_function_call(
    name="create_support_request",
    args=None,
    call_id="call-1",
):
    return SimpleNamespace(
        name=name,
        args=args or {
            "title": "Laptop issue",
            "description": "Laptop not starting",
            "category": "Technical",
            "priority": "High",
        },
        id=call_id,
    )
def test_gemini_tool_call_execution_and_final_answer(setup_agent):
    ctx = setup_agent
    tool_call = make_function_call()
    ctx.client.models.generate_content.side_effect = [
        make_response([
            agent.types.Part(function_call=tool_call)
        ]),
        make_response(
            [agent.types.Part(text="Proposal submitted.")],
            text="Proposal submitted.",
        ),
    ]
    result = agent.run_workflow_agent(
        "Create a support request for my laptop.",
        ctx.db,
        ctx.user,
        ctx.request,
    )
    assert result == "Proposal submitted."
    assert len(ctx.executed_tools) == 1
    assert ctx.executed_tools[0]["function_name"] == (
        "create_support_request"
    )
    assert ctx.client.models.generate_content.call_count == 2
    second_call = (
        ctx.client.models.generate_content.call_args_list[1]
    )
    contents = second_call.kwargs["contents"]
    function_response = contents[-1].parts[0].function_response
    assert function_response.name == "create_support_request"
    assert function_response.id == "call-1"
    assert function_response.response["success"] is True
def test_automatic_function_execution_is_disabled(setup_agent):
    ctx = setup_agent
    ctx.client.models.generate_content.return_value = make_response(
        [agent.types.Part(text="Hello.")],
        text="Hello.",
    )
    agent.run_workflow_agent(
        "Hello",
        ctx.db,
        ctx.user,
        ctx.request,
    )
    config = (
        ctx.client.models.generate_content.call_args.kwargs["config"]
    )
    assert config.automatic_function_calling.disable is True
def test_unknown_function_is_handled_safely(setup_agent, monkeypatch):
    ctx = setup_agent
    def reject_unknown(**kwargs):
        raise HTTPException(
            status_code=400,
            detail="Unknown workflow function",
        )
    monkeypatch.setattr(
        agent, "execute_workflow_tool", reject_unknown
    )
    ctx.client.models.generate_content.side_effect = [
        make_response([
            agent.types.Part(
                function_call=make_function_call(
                    name="unknown_function"
                )
            )
        ]),
        make_response(
            [agent.types.Part(text="Unable to execute tool.")],
            text="Unable to execute tool.",
        ),
    ]
    result = agent.run_workflow_agent(
        "Run an unknown operation",
        ctx.db,
        ctx.user,
        ctx.request,
    )
    assert result == "Unable to execute tool."
    contents = (
        ctx.client.models.generate_content.call_args_list[1]
        .kwargs["contents"]
    )
    tool_result = contents[-1].parts[0].function_response.response
    assert tool_result["success"] is False
    assert tool_result["status_code"] == 400
def test_maximum_tool_call_limit(setup_agent):
    ctx = setup_agent
    six_calls = [
        agent.types.Part(
            function_call=make_function_call(
                call_id=f"call-{i}"
            )
        )
        for i in range(6)
    ]
    ctx.client.models.generate_content.return_value = (
        make_response(six_calls)
    )
    with pytest.raises(
        RuntimeError,
        match="Maximum workflow tool calls exceeded",
    ):
        agent.run_workflow_agent(
            "Perform several operations",
            ctx.db,
            ctx.user,
            ctx.request,
        )
    assert ctx.executed_tools == []
    assert ctx.client.models.generate_content.call_count == 1
def test_exactly_five_tool_calls_are_allowed(setup_agent):
    ctx = setup_agent
    five_calls = [
        agent.types.Part(
            function_call=make_function_call(
                call_id=f"call-{i}"
            )
        )
        for i in range(5)
    ]
    ctx.client.models.generate_content.side_effect = [
        make_response(five_calls),
        make_response(
            [agent.types.Part(text="Completed.")],
            text="Completed.",
        ),
    ]
    result = agent.run_workflow_agent(
        "Perform five operations",
        ctx.db,
        ctx.user,
        ctx.request,
    )
    assert result == "Completed."
    assert len(ctx.executed_tools) == 5
def test_langfuse_is_optional(setup_agent, monkeypatch):
    ctx = setup_agent
    monkeypatch.setattr(
        agent, "observe",
        lambda **kwargs: nullcontext(None)
    )
    monkeypatch.setattr(
        agent, "update_observation",
        lambda *args, **kwargs: None
    )
    ctx.client.models.generate_content.return_value = make_response(
        [agent.types.Part(text="Working without Langfuse.")],
        text="Working without Langfuse.",
    )
    result = agent.run_workflow_agent(
        "Hello",
        ctx.db,
        ctx.user,
        ctx.request,
    )
    assert result == "Working without Langfuse."
def test_empty_message_rejected(setup_agent):
    ctx = setup_agent
    with pytest.raises(ValueError, match="Message cannot be empty"):
        agent.run_workflow_agent(
            "   ",
            ctx.db,
            ctx.user,
            ctx.request,
        )
    ctx.client.models.generate_content.assert_not_called()
def test_empty_gemini_response_rejected(setup_agent):
    ctx = setup_agent
    ctx.client.models.generate_content.return_value = SimpleNamespace(
        candidates=[],
        text=None,
    )
    with pytest.raises(
        RuntimeError,
        match="Gemini returned no response candidates",
    ):
        agent.run_workflow_agent(
            "Hello",
            ctx.db,
            ctx.user,
            ctx.request,
        )
