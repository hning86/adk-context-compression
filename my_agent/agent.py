from google.adk import Agent
from google.adk.tools.google_search_tool import GoogleSearchTool
from google.adk.tools import FunctionTool
from .tools import store_info, retrieve_info

# 1. Initialize the tools
# Note: Currently, combining GoogleSearchTool with FunctionTools results in an API error.
# Prioritizing explicit state tools as requested.
store_tool = FunctionTool(func=store_info)
retrieve_tool = FunctionTool(func=retrieve_info)

from google.adk.apps import App
from google.adk.apps.app import EventsCompactionConfig
from google.adk.apps.compaction import LlmEventSummarizer
from google.adk.models import Gemini

# 2. Create the agent and equip it with the state tools
root_agent = Agent(
    name="StateAgent",
    instruction=(
        "You are a helpful assistant that manages session information.\n"
        "1. Use 'store_info' to explicitly save key facts the user provides about themselves or their context into the session state.\n"
        "2. Use 'retrieve_info' to check for previously saved facts in the session state before answering questions about user context.\n"
        "Always favor explicit state storage for critical information like names, locations, and important personal details."
    ),
    tools=[store_tool, retrieve_tool]
)

# 3. Create the App with Context Compaction
# This is exported so 'adk web' and 'adk run' pick up the config automatically
app = App(
    name="my_agent",
    root_agent=root_agent,
    events_compaction_config=EventsCompactionConfig(
        summarizer=LlmEventSummarizer(llm=Gemini(model_name="gemini-2.0-flash")),
        compaction_interval=2,
        overlap_size=1
    )
)
