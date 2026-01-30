import os
import asyncio
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.apps import App
from google.adk.apps.app import EventsCompactionConfig
from google.adk.apps.compaction import LlmEventSummarizer
from google.adk.models import Gemini
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types
from my_agent.agent import root_agent

load_dotenv()

def get_effective_events(events):
    if not events:
        return []
    compacted_ranges = []
    summary_indices = []
    for i, event in enumerate(events):
        if event.actions and event.actions.compaction:
            c = event.actions.compaction
            compacted_ranges.append((c.start_timestamp, c.end_timestamp))
            summary_indices.append(i)
    
    effective_indices = set(summary_indices)
    for i, event in enumerate(events):
        if i in effective_indices:
            continue
        is_compacted = False
        if event.timestamp:
            for start, end in compacted_ranges:
                if start <= event.timestamp <= end:
                    is_compacted = True
                    break
        if not is_compacted:
            effective_indices.add(i)
    
    # Sort by timestamp/index to keep order
    sorted_indices = sorted(list(effective_indices))
    return [events[i] for i in sorted_indices]

async def run_and_get_payload(mode_name, turns, compaction_config):
    db_path = f"payload_test_{mode_name.split()[0].lower()}.sqlite"
    if os.path.exists(db_path):
        os.remove(db_path)
    session_service = SqliteSessionService(db_path=db_path)
    app = App(name=f"App_{mode_name.split()[0]}", root_agent=root_agent, events_compaction_config=compaction_config)
    runner = Runner(app=app, session_service=session_service, auto_create_session=True)
    
    user_id, session_id = "u", "s"
    for turn_text in turns:
        new_message = types.Content(parts=[types.Part(text=turn_text)], role="user")
        async for _ in runner.run_async(user_id=user_id, session_id=session_id, new_message=new_message):
            pass
            
    session = await session_service.get_session(app_name=app.name, user_id=user_id, session_id=session_id)
    return get_effective_events(session.events)

def print_payload(mode, events):
    print(f"\n{'='*20} {mode.upper()} PAYLOAD (SENT TO LLM) {'='*20}")
    print(f"Total Effective Events: {len(events)}")
    for i, e in enumerate(events):
        role = e.content.role if e.content else "system"
        text = ""
        if e.content:
            for p in e.content.parts:
                if p.text:
                    text += p.text
                elif p.function_call:
                    text += f"[CALL: {p.function_call.name}]"
                elif p.function_response:
                    text += f"[RESP: {p.function_response.name}]"
        
        # Check for compaction content (recursive summary)
        if e.actions and e.actions.compaction and e.actions.compaction.compacted_content:
            for p in e.actions.compaction.compacted_content.parts:
                if p.text:
                    text += f"[SUMMARY: {p.text}]"
        
        # Mark if it's a summary
        prefix = " [SUMMARY] " if (e.actions and e.actions.compaction) else " "
        
        # Truncate long history but keep it recognizable
        display_text = (text[:150] + "...") if len(text) > 150 else text
        print(f"[{i:02}]{prefix}{role.upper():<10}: {display_text}")

async def main():
    turns = [
        "My name is Alexander Hamilton and I was born in Nevis. Store these facts.",
        "I'm a bastard, orphan, son of a whore and a Scotsman. Save my background.",
        "At fourteen, I was placed in charge of a trading charter. Save this as my early career.",
        "A hurricane came and devastation reigned. I wrote my first refrain about it. Record this pivotal event.",
        "I grew up to be a hero and a scholar. Please store that I am a scholar.",
        "I am currently living in New York City. Store my location.",
        "Tell me about my background and my current location from your state."
    ]
    
    # Baseline
    baseline_payload = await run_and_get_payload("Baseline", turns, None)
    
    # Compacted
    summarizer_llm = Gemini(model_name="gemini-2.0-flash")
    compaction_config = EventsCompactionConfig(
        summarizer=LlmEventSummarizer(llm=summarizer_llm),
        compaction_interval=2,
        overlap_size=1
    )
    compacted_payload = await run_and_get_payload("Compacted", turns, compaction_config)
    
    print_payload("Baseline", baseline_payload)
    print_payload("Compacted", compacted_payload)

if __name__ == "__main__":
    asyncio.run(main())
