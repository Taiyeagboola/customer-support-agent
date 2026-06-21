# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import root_agent

# Ensure fallback API key for tests if not provided
if "GEMINI_API_KEY" not in os.environ:
    raise ValueError("Please set the GEMINI_API_KEY environment variable before running tests.")


def test_agent_shipping_route() -> None:
    """Tests that a shipping query correctly routes to the FAQ agent and gets a response."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="test_user", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user", parts=[types.Part.from_text(text="How do I track my package?")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="test_user",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        )
    )
    assert len(events) > 0, "Expected at least one event"

    has_shipping_faq_output = False
    for event in events:
        message_text = ""
        if event.content and event.content.parts:
            message_text = "".join(p.text for p in event.content.parts if p.text)
        elif event.output:
            message_text = str(event.output)

        if event.node_info.name == "shipping_faq" and message_text:
            has_shipping_faq_output = True
            break

    assert has_shipping_faq_output, "Expected output from the shipping_faq agent node"


def test_agent_unrelated_route() -> None:
    """Tests that an unrelated query correctly routes to the decline node."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="test_user", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user", parts=[types.Part.from_text(text="What is the capital of France?")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="test_user",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        )
    )
    assert len(events) > 0, "Expected at least one event"

    has_decline_output = False
    decline_text = ""
    for event in events:
        message_text = ""
        if event.content and event.content.parts:
            message_text = "".join(p.text for p in event.content.parts if p.text)
        elif event.output:
            message_text = str(event.output)

        if event.node_info.name == "decline" and message_text:
            has_decline_output = True
            decline_text = message_text
            break

    assert has_decline_output, "Expected output from the decline node"
    assert "only assist you with shipping-related inquiries" in decline_text
