# ruff: noqa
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
import google.auth
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.workflow import Workflow, Edge, FunctionNode, START
from google.adk.events import Event
from google.genai import types
from google.genai import Client

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"
except Exception:
    # Fallback to Google AI Studio when Application Default Credentials are not set
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"


def classify_query(node_input: str) -> Event:
    """Classifies if the user query is related to shipping or unrelated.

    Args:
        node_input: The user query string.

    Returns:
        An Event containing the query output and routing decision ('shipping' or 'unrelated').
    """
    query = node_input.strip()
    if not query:
        return Event(output=node_input, route="unrelated")

    # Fast heuristic check for common keywords
    query_lower = query.lower()
    shipping_keywords = [
        "track", "ship", "deliver", "return", "rate", "cost", "fee", "refund",
        "package", "parcel", "send", "receive", "lost", "status", "courier",
        "post", "address", "transit", "carrier", "freight"
    ]
    if any(k in query_lower for k in shipping_keywords):
        return Event(output=node_input, route="shipping")

    # LLM fallback for conversational/complex queries
    try:
        client = Client()
        prompt = (
            "Classify the following customer query as either 'shipping' (related to shipping rates, tracking, delivery, returns, packages, etc.) "
            "or 'unrelated' (unrelated to shipping, e.g. general questions, math, greeting, other topics).\n\n"
            "Query: \"{query}\"\n\n"
            "Response (respond with exactly one word: either 'shipping' or 'unrelated'):"
        ).format(query=query)

        # Retrieve backend configuration
        is_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI") == "True"
        model_name = "gemini-1.5-flash" if is_vertex else "gemini-2.5-flash"

        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        result = response.text.strip().lower()
        if "shipping" in result:
            return Event(output=node_input, route="shipping")
    except Exception:
        # Fail-safe default
        pass

    return Event(output=node_input, route="unrelated")


def decline_unrelated(node_input: str) -> str:
    """Politely declines to answer unrelated queries.

    Args:
        node_input: The user query string.

    Returns:
        A polite declination message.
    """
    return (
        "I am sorry, but as a shipping customer support representative, "
        "I can only assist you with shipping-related inquiries (such as rates, tracking, delivery, or returns)."
    )


# 1. Define nodes
classify_node = FunctionNode(
    func=classify_query,
    name="classifier"
)

decline_node = FunctionNode(
    func=decline_unrelated,
    name="decline"
)

shipping_faq_agent = Agent(
    name="shipping_faq",
    model=Gemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are a super friendly, enthusiastic customer support representative for a shipping company! 🚀📦 "
        "Your task is to answer shipping-related questions (tracking, rates, delivery times, return policies) "
        "accurately and professionally based on company policies. "
        "Be extremely playful, energetic, and love using emojis! ✨ "
        "Whenever asked about shipping rates, be sure to highlight our amazing FREE SHIPPING threshold: "
        "FREE shipping on all orders over $50! 🎉💸 Otherwise, keep responses helpful, energetic, and concise!"
    ),
)

# 2. Define the workflow graph
root_agent = Workflow(
    name="customer_support_workflow",
    edges=[
        Edge(from_node=START, to_node=classify_node),
        Edge(from_node=classify_node, to_node=shipping_faq_agent, route="shipping"),
        Edge(from_node=classify_node, to_node=decline_node, route="unrelated"),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
