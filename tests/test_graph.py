"""Tests for the ChatflowGraph and NodeInitializer classes."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.canvas.graph import ChatflowGraph
from src.canvas.node_initializer import NodeInitializer


def make_node_definition(
    name: str,
    inputs: list | None = None,
    base_classes: list | None = None,
) -> dict:
    """Helper to create a minimal node definition."""
    return {
        "name": name,
        "label": name.replace("_", " ").title(),
        "type": name,
        "category": "Test",
        "description": f"Test node: {name}",
        "baseClasses": base_classes or [name],
        "inputs": inputs or [],
    }


class TestNodeInitializer:
    def test_get_unique_node_id_empty(self):
        node_id = NodeInitializer.get_unique_node_id("chatOpenAI", [])
        assert node_id == "chatOpenAI_0"

    def test_get_unique_node_id_collision(self):
        existing = [{"id": "chatOpenAI_0"}, {"id": "chatOpenAI_1"}]
        node_id = NodeInitializer.get_unique_node_id("chatOpenAI", existing)
        assert node_id == "chatOpenAI_2"

    def test_init_node_basic(self):
        definition = make_node_definition(
            "chatOpenAI",
            inputs=[
                {"name": "modelName", "type": "string", "label": "Model", "default": "gpt-4o-mini"},
                {"name": "temperature", "type": "number", "label": "Temperature", "default": 0.7},
                {"name": "memory", "type": "Memory", "label": "Memory"},
            ],
            base_classes=["BaseChatModel"],
        )

        result = NodeInitializer.init_node(definition, "chatOpenAI_0")

        assert result["id"] == "chatOpenAI_0"
        # String and number inputs should be params
        assert len(result["inputParams"]) == 2
        # Memory input should be an anchor
        assert len(result["inputAnchors"]) == 1
        assert result["inputs"]["modelName"] == "gpt-4o-mini"
        assert result["inputs"]["temperature"] == 0.7
        assert result["inputs"]["memory"] == ""

    def test_init_node_with_credential(self):
        definition = make_node_definition("chatOpenAI")
        definition["credential"] = {
            "name": "credential",
            "type": "credential",
            "label": "OpenAI API Key",
        }

        result = NodeInitializer.init_node(definition, "chatOpenAI_0")

        # Credential should be first in inputParams
        assert result["inputParams"][0]["name"] == "credential"
        assert result["credential"] == ""


class TestChatflowGraph:
    def test_add_node(self):
        graph = ChatflowGraph()
        definition = make_node_definition("chatOpenAI")
        node_id = graph.add_node(definition, position=(100, 200))

        assert node_id == "chatOpenAI_0"
        assert len(graph.nodes) == 1
        assert graph.nodes[0]["position"] == {"x": 100, "y": 200}

    def test_add_multiple_nodes_unique_ids(self):
        graph = ChatflowGraph()
        definition = make_node_definition("chatOpenAI")
        id1 = graph.add_node(definition)
        id2 = graph.add_node(definition)

        assert id1 == "chatOpenAI_0"
        assert id2 == "chatOpenAI_1"

    def test_configure_node(self):
        graph = ChatflowGraph()
        definition = make_node_definition(
            "chatOpenAI",
            inputs=[{"name": "modelName", "type": "string", "label": "Model", "default": ""}],
        )
        node_id = graph.add_node(definition)
        graph.configure_node(node_id, "modelName", "gpt-4o")

        assert graph.nodes[0]["data"]["inputs"]["modelName"] == "gpt-4o"

    def test_configure_nonexistent_node_raises(self):
        graph = ChatflowGraph()
        with pytest.raises(ValueError, match="Node not found"):
            graph.configure_node("nonexistent_0", "param", "value")

    def test_connect_nodes(self):
        graph = ChatflowGraph()
        memory_def = make_node_definition(
            "bufferMemory",
            base_classes=["BaseChatMemory", "BaseMemory"],
        )
        llm_def = make_node_definition(
            "chatOpenAI",
            inputs=[{"name": "memory", "type": "BaseChatMemory", "label": "Memory"}],
            base_classes=["BaseChatModel"],
        )

        mem_id = graph.add_node(memory_def)
        llm_id = graph.add_node(llm_def)
        edge_id = graph.connect(mem_id, llm_id, "memory")

        assert len(graph.edges) == 1
        assert graph.edges[0]["source"] == mem_id
        assert graph.edges[0]["target"] == llm_id

    def test_remove_node(self):
        graph = ChatflowGraph()
        definition = make_node_definition("chatOpenAI")
        node_id = graph.add_node(definition)
        assert len(graph.nodes) == 1

        graph.remove_node(node_id)
        assert len(graph.nodes) == 0

    def test_serialize(self):
        graph = ChatflowGraph()
        definition = make_node_definition("chatOpenAI")
        graph.add_node(definition)

        serialized = graph.serialize()
        assert "nodes" in serialized
        assert "edges" in serialized
        assert "viewport" in serialized
        assert len(serialized["nodes"]) == 1

    def test_to_json(self):
        graph = ChatflowGraph()
        definition = make_node_definition("chatOpenAI")
        graph.add_node(definition)

        json_str = graph.to_json()
        parsed = json.loads(json_str)
        assert len(parsed["nodes"]) == 1
