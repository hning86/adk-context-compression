from google.adk.tools import ToolContext

async def store_info(key: str, value: str, tool_context: ToolContext) -> str:
    """Stores key information in the long-term session state for later retrieval.
    
    Args:
        key: The unique identifier for the information (e.g., 'user_name').
        value: The information to store.
        tool_context: The context provided by ADK.
    """
    tool_context.state[key] = value
    return f"Successfully stored '{key}' as '{value}' in session state."

async def retrieve_info(key: str, tool_context: ToolContext) -> str:
    """Retrieves specifically stored information from the session state.
    
    Args:
        key: The identifier for the information to retrieve.
        tool_context: The context provided by ADK.
    """
    value = tool_context.state.get(key)
    if value:
        return f"Retrieved from session state - {key}: {value}"
    return f"No information found for key '{key}' in current session state."
