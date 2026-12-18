from time import perf_counter

from fastapi import HTTPException, Request
from google.genai import types
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.observability import (
    extract_gemini_usage,
    observe,
    update_observation,
)
from app.services.ai_usage import record_ai_usage
from app.services.workflow_tool_executor import execute_workflow_tool
from app.services.workflow_tools import WORKFLOW_TOOLS
from app.shared.ai_service import ai_service

MAX_TOOL_CALLS = 5
def _generate_workflow_response(
    client,
    *,
    contents,
    config,
    user_id,
):
    """Generate one Gemini response and persist its usage."""
    started_at = perf_counter()
    model_name = settings.gemini_generation_model
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=config,
        )
        usage = extract_gemini_usage(
            getattr(response, "usage_metadata", None)
        )
        record_ai_usage(
            user_id=user_id,
            model_name=model_name,
            operation="workflow-agent",
            input_tokens=usage.get("input", 0),
            output_tokens=usage.get("output", 0),
            latency_ms=max(
                0,
                int((perf_counter() - started_at) * 1000),
            ),
            status="success",
        )
        return response
    except Exception:
        record_ai_usage(
            user_id=user_id,
            model_name=model_name,
            operation="workflow-agent",
            latency_ms=max(
                0,
                int((perf_counter() - started_at) * 1000),
            ),
            status="failure",
        )
        raise
def run_workflow_agent(
    message: str,
    db: Session,
    current_user,
    request: Request,
) -> str:
    """Run Gemini with manually controlled workflow tool execution."""
    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")
    client = ai_service._get_client()
    contents = [
        types.Content(
            role="user",
            parts=[types.Part(text=message)],
        )
    ]
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are an enterprise workflow assistant. "
            "You can propose employee support requests and retrieve "
            "authorized support request statuses using the available "
            "tools. Never claim that a support request has been created "
            "when only a pending approval proposal exists. "
            "A support request is created only after approval. "
            "Use tools when required. Never invent tool results."
        ),
        tools=WORKFLOW_TOOLS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            disable=True
        ),
        temperature=0.2,
    )
    response = _generate_workflow_response(
        client,
        contents=contents,
        config=config,
        user_id=current_user.id,
    )
    tool_call_count = 0
    while True:
        if not response.candidates:
            raise RuntimeError("Gemini returned no response candidates.")
        model_content = response.candidates[0].content
        if model_content is None or not model_content.parts:
            raise RuntimeError("Gemini returned an empty response.")
        function_calls = [
            part.function_call
            for part in model_content.parts
            if part.function_call is not None
        ]
        if not function_calls:
            answer = response.text
            if not answer or not answer.strip():
                raise RuntimeError("Gemini returned an empty answer.")
            return answer.strip()
        if tool_call_count + len(function_calls) > MAX_TOOL_CALLS:
            raise RuntimeError("Maximum workflow tool calls exceeded.")
        contents.append(model_content)
        function_response_parts = []
        for function_call in function_calls:
            tool_call_count += 1
            with observe(
                name="workflow-tool-execution",
                as_type="tool",
                model=settings.gemini_generation_model,
                metadata={"tool_name": function_call.name},
            ) as observation:
                try:
                    result = execute_workflow_tool(
                        function_name=function_call.name,
                        arguments=function_call.args,
                        db=db,
                        current_user=current_user,
                        request=request,
                    )
                except HTTPException as exc:
                    result = {
                        "success": False,
                        "error": exc.detail,
                        "status_code": exc.status_code,
                    }
                except (TypeError, ValueError):
                    result = {
                        "success": False,
                        "error": "Invalid tool arguments.",
                    }
                update_observation(
                    observation,
                    output={
                        "success": result.get("success", False),
                        "tool_name": function_call.name,
                    },
                )
            function_response_parts.append(
                types.Part(
                    function_response=types.FunctionResponse(
                        id=function_call.id,
                        name=function_call.name,
                        response=result,
                    )
                )
            )
        contents.append(
            types.Content(
                role="user",
                parts=function_response_parts,
            )
        )
        response = _generate_workflow_response(
            client,
            contents=contents,
            config=config,
            user_id=current_user.id,
        )
