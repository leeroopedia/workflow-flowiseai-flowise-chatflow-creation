"""
Node registry for discovering and filtering available components.

Provides convenience methods for browsing the Flowise component catalog,
filtering by category, and finding nodes by name.
"""

import logging
from typing import Any, Dict, List, Optional

from src.api.nodes import NodesAPI

logger = logging.getLogger(__name__)


class NodeRegistry:
    """Cached registry of available Flowise component nodes.

    Fetches all node definitions once and provides filtering/search methods.

    Args:
        nodes_api: Configured NodesAPI instance.
    """

    def __init__(self, nodes_api: NodesAPI) -> None:
        self._api = nodes_api
        self._nodes: Optional[List[Dict[str, Any]]] = None

    def load(self) -> None:
        """Fetch and cache all node definitions from the server."""
        logger.info("Loading node registry from server")
        self._nodes = self._api.get_all()
        logger.info("Loaded %d node definitions", len(self._nodes))

    @property
    def all_nodes(self) -> List[Dict[str, Any]]:
        """All cached node definitions. Triggers load if not yet fetched."""
        if self._nodes is None:
            self.load()
        return self._nodes  # type: ignore[return-value]

    def find_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Find a node definition by its component name.

        Args:
            name: Component name (e.g., "chatOpenAI", "bufferMemory").

        Returns:
            Node definition or None if not found.
        """
        for node in self.all_nodes:
            if node.get("name") == name:
                return node
        return None

    def find_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Filter node definitions by category.

        Args:
            category: Category name. Common categories include:
                "Chat Models", "LLMs", "Memory", "Tools",
                "Document Loaders", "Text Splitters", "Vector Stores",
                "Embeddings", "Output Parsers", "Utilities", "Chains".

        Returns:
            List of matching node definitions.
        """
        return [
            n for n in self.all_nodes if n.get("category") == category
        ]

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Search node definitions by name or label (case-insensitive).

        Args:
            query: Search text to match against node name, label, or description.

        Returns:
            List of matching node definitions, sorted by relevance.
        """
        query_lower = query.lower()
        results = []
        for node in self.all_nodes:
            name = node.get("name", "").lower()
            label = node.get("label", "").lower()
            desc = node.get("description", "").lower()
            if query_lower in name:
                results.append((0, node))  # Exact name match
            elif query_lower in label:
                results.append((1, node))  # Label match
            elif query_lower in desc:
                results.append((2, node))  # Description match
        results.sort(key=lambda x: x[0])
        return [r[1] for r in results]

    def list_categories(self) -> List[str]:
        """List all unique node categories.

        Returns:
            Sorted list of category names.
        """
        categories = {n.get("category", "") for n in self.all_nodes}
        return sorted(c for c in categories if c)
