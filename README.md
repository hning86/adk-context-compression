# ADK Agent: Persistent State & Context Compaction

This project demonstrates an advanced agent built with the **Google Agent Development Kit (ADK)**. It focuses on two core engineering challenges in LLM agent development: **persistent session state** and **context efficiency**.

## Core Features

### 1. Explicit Session State Management
The agent is equipped with custom tools (`store_info` and `retrieve_info`) that allow it to manually manage a persistent JSON state within its session. This is useful for:
- Saving user preferences (e.g., "Always use metric units").
- Remembering critical context (e.g., "The user is Alexander Hamilton").
- Reducing history lookups by providing the LLM with a direct "memory" dictionary.

### 2. Automated Context Compaction (Compression)
As conversations grow, the token count sent to the LLM can become massive, increasing latency and cost. This project uses ADK's **EventsCompactionConfig** to automatically summarize older messages.
- **Audit Trail:** The local SQLite database keeps 100% of the raw messages.
- **LLM Payload:** Only the most recent messages + a concise summary of the past are sent to Gemini.
- **Efficiency:** Our tests show an **~85-90% reduction** in effective context size for long-running sessions.

---

## Key Scripts

| Script | Purpose |
| :--- | :--- |
| `main.py` | The root entry point for running the agent in the terminal. |
| `test.py` | A 10-turn automated conversation (Hamilton-themed) that verifies tool usage and state persistence. |
| `compression_test.py` | A side-by-side metric comparison showing how "Compacted" mode keeps the LLM payload small. |
| `compare_payloads.py` | A deep dive that prints the actual text sent to the LLM, showing exactly what those "Summaries" look like. |

---

## Project Structure
- `my_agent/`: The core agent package.
    - `agent.py`: Exports the `root_agent` and the `App` configuration (including compaction).
    - `tools.py`: Implementations of `store_info` and `retrieve_info`.
- `main.py`: Local runner initialization and entry point.
- `.env`: API key configuration.

---

## Getting Started

1.  **Install dependencies**:
    ```bash
    uv sync
    ```
2.  **Configure API Key**: Add your `GEMINI_API_KEY` to the `.env` file.
3.  **Run the Web UI**:
    To see the agent in a beautiful interface with a step-by-step trace:
    ```bash
    adk web
    ```
4.  **Run the analysis scripts**:
    ```bash
    uv run python test.py             # Verify state storage
    uv run python compression_test.py  # Verify token efficiency
    uv run python compare_payloads.py  # Inspect raw LLM prompts
    ```

---

## Technical Implementation

### Session Persistence
We use `SqliteSessionService` to store all agent events (messages, tool calls, and results) in local SQLite databases. This ensures that even if the process restarts, the agent remembers everything.

### Compaction Logic
In `my_agent/agent.py`, we define an `App` with `compaction_interval=2`. 
- Every two new turns, ADK triggers an `LlmEventSummarizer`.
- It uses Gemini 2.0 Flash to recursively compress previous events into a single "Summary Event."
- This drastically reduces the number of tokens Gemini needs to process in every subsequent turn.

### State Management
The `store_info` tool modifies the `ToolContext.state` dictionary. ADK's `Runner` automatically handles the delta updates and ensures the state is correctly merged and persisted in the session database.
