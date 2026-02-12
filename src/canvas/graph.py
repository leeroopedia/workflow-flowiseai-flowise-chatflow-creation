"""
Chatflow graph builder.

Provides a programmatic interface for constructing chatflow graphs —
adding nodes, configuring parameters, connecting nodes, and serializing
the result for the Flowise API. This mirrors the ReactFlow canvas
operations from packages/ui/src/views/canvas/index.jsx.
"""

import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from src.canvas.node_initializer import NodeInitializer

logger = logging.getLogger(__name__)


class ChatflowGraph:
    """In-memory representation of a chatflow graph.

    Build a chatflow programmatically by adding nodes, configuring their
    parameters, and connecting them with edges.

    Example:
        >>> graph = ChatflowGraph()
        >>> graph.add_node(llm_definition, position=(300, 200))
        'chatOpenAI_0'
        >>> graph.add_node(memory_definition, position=(100, 200))
        'bufferMemory_0'
        >>> graph.connect("bufferMemory_0", "chatOpenAI_0", "memory")
        >>> flow_data = graph.serialize()
    """

    def __init__(self) -> None:
        self._nodes: List[Dict[str, Any]] = []
        self._edges: List[Dict[str, Any]] = []
        self._initializer = NodeInitializer()

    @property
    def nodes(self) -> List[Dict[str, Any]]:
        """Current list of nodes in the graph."""
        return list(self._nodes)

    @property
    def edges(self) -> List[Dict[str, Any]]:
        """Current list of edges in the graph."""
        return list(self._edges)

    def add_node(
        self,
        node_definition: Dict[str, Any],
        position: Tuple[float, float] = (0.0, 0.0),
        node_id: Optional[str] = None,
    ) -> str:
        """Add a node to the graph from a server-provided node definition.

        Args:
            node_definition: Raw node definition from the /nodes API endpoint.
            position: (x, y) position on the canvas.
            node_id: Optional specific node ID. Auto-generated if not provided.

        Returns:
            The assigned node ID.
        """
        if node_id is None:
            node_id = self._initializer.get_unique_node_id(
                node_definition["name"], self._nodes
            )

        initialized = self._initializer.init_node(node_definition, node_id)

        node = {
            "id": node_id,
            "position": {"x": position[0], "y": position[1]},
            "type": "customNode",
            "data": initialized,
            "width": 300,
            "height": 500,
        }
        self._nodes.append(node)
        logger.info(
            "Added node id=%s type=%s at (%s, %s)",
            node_id,
            node_definition.get("name"),
            position[0],
            position[1],
        )
        return node_id

    def configure_node(
        self, node_id: str, param_name: str, value: Any
    ) -> None:
        """Set a parameter value on a node.

        Args:
            node_id: Target node ID.
            param_name: Parameter name as defined in the node's inputs.
            value: New value for the parameter.

        Raises:
            ValueError: If the node_id is not found in the graph.
        """
        node = self._find_node(node_id)
        if node is None:
            raise ValueError(f"Node not found: {node_id}")

        node["data"]["inputs"][param_name] = value
        logger.debug(
            "Configured node=%s param=%s value=%s",
            node_id,
            param_name,
            repr(value)[:80],
        )

    def connect(
        self,
        source_id: str,
        target_id: str,
        target_input: str,
        source_output: Optional[str] = None,
    ) -> str:
        """Connect two nodes with an edge.

        Args:
            source_id: Source node ID.
            target_id: Target node ID.
            target_input: Name of the target node's input anchor.
            source_output: Name of the source node's output anchor.
                If not provided, uses the node's primary output.

        Returns:
            The generated edge ID.

        Raises:
            ValueError: If source or target node is not found.
        """
        source_node = self._find_node(source_id)
        target_node = self._find_node(target_id)

        if source_node is None:
            raise ValueError(f"Source node not found: {source_id}")
        if target_node is None:
            raise ValueError(f"Target node not found: {target_id}")

        # Resolve source handle
        source_handle = self._resolve_source_handle(source_node, source_output)
        # Resolve target handle
        target_handle = self._resolve_target_handle(target_node, target_input)

        edge_id = f"{source_id}-{target_id}-{target_input}"
        edge = {
            "id": edge_id,
            "source": source_id,
            "target": target_id,
            "sourceHandle": source_handle,
            "targetHandle": target_handle,
            "type": "buttonedge",
        }
        self._edges.append(edge)

        # Update target node's input to reference the source
        target_node["data"]["inputs"][target_input] = (
            f"{{{{{source_id}.data.instance}}}}"
        )

        logger.info(
            "Connected %s -> %s (input=%s)",
            source_id,
            target_id,
            target_input,
        )
        return edge_id

    def remove_node(self, node_id: str) -> None:
        """Remove a node and all its connected edges from the graph.

        Args:
            node_id: The node ID to remove.
        """
        self._nodes = [n for n in self._nodes if n["id"] != node_id]
        self._edges = [
            e
            for e in self._edges
            if e["source"] != node_id and e["target"] != node_id
        ]
        logger.info("Removed node id=%s", node_id)

    def serialize(self) -> Dict[str, Any]:
        """Serialize the graph to the format expected by the Flowise API.

        Returns:
            Dictionary with 'nodes', 'edges', and 'viewport' keys,
            matching the ReactFlow toObject() output format.
        """
        return {
            "nodes": self._nodes,
            "edges": self._edges,
            "viewport": {"x": 0, "y": 0, "zoom": 0.8},
        }

    def to_json(self) -> str:
        """Serialize the graph to a JSON string.

        Returns:
            JSON string of the serialized graph.
        """
        return json.dumps(self.serialize(), indent=2)

    def _find_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Find a node by ID."""
        for node in self._nodes:
            if node["id"] == node_id:
                return node
        return None

    def _resolve_source_handle(
        self, node: Dict[str, Any], output_name: Optional[str]
    ) -> str:
        """Resolve the source handle ID for a connection."""
        anchors = node["data"].get("outputAnchors", [])
        if not anchors:
            return f"{node['id']}-output"

        anchor = anchors[0]
        # If it's an options-type anchor, find the specific option
        if anchor.get("type") == "options" and anchor.get("options"):
            if output_name:
                for opt in anchor["options"]:
                    if opt["name"] == output_name:
                        return opt["id"]
            return anchor["options"][0]["id"]

        return anchor.get("id", f"{node['id']}-output")

    def _resolve_target_handle(
        self, node: Dict[str, Any], input_name: str
    ) -> str:
        """Resolve the target handle ID for a connection."""
        for anchor in node["data"].get("inputAnchors", []):
            if anchor["name"] == input_name:
                return anchor["id"]
        return f"{node['id']}-input-{input_name}"
