#!/usr/bin/env python3
"""
Example: Create a simple conversational chatflow programmatically.

This example demonstrates building a basic chatflow with an OpenAI
chat model and buffer memory, then saving it to Flowise.

Prerequisites:
    - Flowise server running at http://localhost:3000
    - OpenAI API key configured as a credential in Flowise
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.api.nodes import NodesAPI
from src.api.prediction import PredictionAPI
from src.canvas.graph import ChatflowGraph
from src.nodes.registry import NodeRegistry


def main() -> None:
    # 1. Connect to Flowise
    client = FlowiseClient(base_url="http://localhost:3000")

    # 2. Load available node definitions
    nodes_api = NodesAPI(client)
    registry = NodeRegistry(nodes_api)
    registry.load()

    # 3. Look up the node definitions we need
    llm_def = registry.find_by_name("chatOpenAI")
    memory_def = registry.find_by_name("bufferMemory")

    if not llm_def or not memory_def:
        print("Required node types not found. Check your Flowise installation.")
        sys.exit(1)

    # 4. Build the chatflow graph
    graph = ChatflowGraph()

    # Add the chat model node
    llm_id = graph.add_node(llm_def, position=(400, 200))
    graph.configure_node(llm_id, "modelName", "gpt-4o-mini")
    graph.configure_node(llm_id, "temperature", 0.7)

    # Add the memory node
    mem_id = graph.add_node(memory_def, position=(100, 200))

    # Connect memory to the LLM
    graph.connect(mem_id, llm_id, "memory")

    # 5. Save the chatflow
    chatflows_api = ChatflowsAPI(client)
    result = chatflows_api.create(
        name="Simple Conversational Bot",
        flow_data=graph.serialize(),
    )

    chatflow_id = result.get("id")
    print(f"Chatflow created: {chatflow_id}")
    print(f"Canvas URL: http://localhost:3000/canvas/{chatflow_id}")

    # 6. Test the chatflow
    prediction_api = PredictionAPI(client)
    response = prediction_api.send_message(chatflow_id, "Hello! What can you do?")
    print(f"\nBot response: {response.get('text', '(no response)')}")


if __name__ == "__main__":
    main()
