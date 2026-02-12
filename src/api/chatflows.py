"""
Chatflow CRUD API client.

Handles creating, reading, updating, and deleting chatflows
on the Flowise server. Maps to packages/ui/src/api/chatflows.js.
"""

import json
import logging
from typing import Any, Dict, List, Optional

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)


class ChatflowsAPI:
    """API client for chatflow operations.

    Args:
        client: Configured FlowiseClient instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def get_all(
        self, page: int = 1, limit: int = 20
    ) -> Dict[str, Any]:
        """List all chatflows with pagination.

        Args:
            page: Page number (1-indexed).
            limit: Number of items per page.

        Returns:
            Dictionary with 'data' (list of chatflows) and 'total' count.
        """
        logger.info("Fetching chatflows page=%d limit=%d", page, limit)
        return self.client.get(
            "/chatflows",
            params={"type": "CHATFLOW", "page": page, "limit": limit},
        )

    def get(self, chatflow_id: str) -> Dict[str, Any]:
        """Get a specific chatflow by ID.

        Args:
            chatflow_id: The chatflow identifier.

        Returns:
            Chatflow object with id, name, flowData, etc.
        """
        logger.info("Fetching chatflow id=%s", chatflow_id)
        return self.client.get(f"/chatflows/{chatflow_id}")

    def create(
        self,
        name: str,
        flow_data: Dict[str, Any],
        deployed: bool = False,
    ) -> Dict[str, Any]:
        """Create a new chatflow.

        Args:
            name: Display name for the chatflow.
            flow_data: Serialized ReactFlow graph (nodes, edges, viewport).
            deployed: Whether the chatflow is immediately deployed.

        Returns:
            Created chatflow object with server-assigned id.
        """
        logger.info("Creating chatflow name=%s", name)
        body = {
            "name": name,
            "flowData": json.dumps(flow_data),
            "type": "CHATFLOW",
            "deployed": deployed,
        }
        return self.client.post("/chatflows", json=body)

    def update(
        self, chatflow_id: str, updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update an existing chatflow.

        Args:
            chatflow_id: The chatflow identifier.
            updates: Dictionary of fields to update. Common fields:
                - name: New display name
                - flowData: Updated serialized graph
                - deployed: Deployment status
                - isPublic: Public access toggle
                - chatbotConfig: JSON string of appearance config

        Returns:
            Updated chatflow object.
        """
        logger.info("Updating chatflow id=%s", chatflow_id)
        return self.client.put(f"/chatflows/{chatflow_id}", json=updates)

    def delete(self, chatflow_id: str) -> Dict[str, Any]:
        """Delete a chatflow.

        Args:
            chatflow_id: The chatflow identifier.

        Returns:
            Deletion confirmation.
        """
        logger.info("Deleting chatflow id=%s", chatflow_id)
        return self.client.delete(f"/chatflows/{chatflow_id}")

    def is_streaming(self, chatflow_id: str) -> bool:
        """Check if a chatflow supports streaming responses.

        Args:
            chatflow_id: The chatflow identifier.

        Returns:
            True if the chatflow's LLM node supports streaming.
        """
        result = self.client.get(f"/chatflows-streaming/{chatflow_id}")
        return bool(result.get("isStreaming", False))

    def has_changed(
        self, chatflow_id: str, last_updated: str
    ) -> bool:
        """Check for concurrent edits since a given timestamp.

        Args:
            chatflow_id: The chatflow identifier.
            last_updated: ISO timestamp of last known update.

        Returns:
            True if the chatflow has been modified since last_updated.
        """
        result = self.client.get(
            f"/chatflows/has-changed/{chatflow_id}/{last_updated}"
        )
        return bool(result.get("hasChanged", False))
