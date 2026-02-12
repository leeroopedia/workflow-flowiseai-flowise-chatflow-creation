"""
Nodes API client.

Fetches available component node definitions from the Flowise server.
Maps to packages/ui/src/api/nodes.js.
"""

import logging
from typing import Any, Dict, List, Optional

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)


class NodesAPI:
    """API client for node definition operations.

    Args:
        client: Configured FlowiseClient instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def get_all(self) -> List[Dict[str, Any]]:
        """Fetch all available component node definitions.

        Returns:
            List of node definition objects, each containing name, label,
            type, category, baseClasses, inputs, outputs, icon, etc.
        """
        logger.info("Fetching all node definitions")
        return self.client.get("/nodes")

    def get_by_name(self, name: str) -> Dict[str, Any]:
        """Get a specific node definition by component name.

        Args:
            name: Node component name (e.g., "chatOpenAI", "bufferMemory").

        Returns:
            Node definition object.
        """
        logger.info("Fetching node name=%s", name)
        return self.client.get(f"/nodes/{name}")

    def get_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get node definitions filtered by category.

        Args:
            category: Category name (e.g., "Chat Models", "Memory",
                "Document Loaders", "Text Splitters", "Vector Stores").

        Returns:
            List of node definitions in the specified category.
        """
        logger.info("Fetching nodes category=%s", category)
        return self.client.get(f"/nodes/category/{category}")

    def execute_load_method(
        self, name: str, body: Dict[str, Any]
    ) -> Any:
        """Execute a node's dynamic option loading method.

        Some node parameters use asyncOptions that load available
        choices from external services (e.g., listing available models).

        Args:
            name: Node component name.
            body: Request body with node configuration context.

        Returns:
            Dynamic option values from the node's load method.
        """
        logger.info("Executing load method for node=%s", name)
        return self.client.post(f"/node-load-method/{name}", json=body)
