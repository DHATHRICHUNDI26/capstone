from google.genai import types

WORKFLOW_FUNCTIONS = [
    types.FunctionDeclaration(
        name="create_support_request",
        description=(
            "Propose a new employee support request. "
            "This creates a pending approval proposal, not a support request."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "title": types.Schema(
                    type=types.Type.STRING,
                    description="Short title of the support request.",
                    min_length=1,
                    max_length=255,
                ),
                "description": types.Schema(
                    type=types.Type.STRING,
                    description="Detailed description of the issue.",
                    min_length=1,
                ),
                "category": types.Schema(
                    type=types.Type.STRING,
                    description="Support request category.",
                ),
                "priority": types.Schema(
                    type=types.Type.STRING,
                    description="Support request priority.",
                ),
            },
            required=["title", "description", "category", "priority"],
        ),
    ),
    types.FunctionDeclaration(
        name="get_support_request_status",
        description=(
            "Retrieve the status of an existing support request "
            "belonging to the authenticated employee or accessible "
            "under the user's authorized role."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "support_request_id": types.Schema(
                    type=types.Type.STRING,
                    description="ID of the support request.",
                ),
            },
            required=["support_request_id"],
        ),
    ),
]
WORKFLOW_TOOLS = [
    types.Tool(function_declarations=WORKFLOW_FUNCTIONS)
]
