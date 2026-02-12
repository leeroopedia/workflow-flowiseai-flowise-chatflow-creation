"""
Prediction API client.

Sends messages to a chatflow and receives AI-generated responses.
Maps to packages/ui/src/api/prediction.js.
"""

import json
import logging
import uuid
from typing import Any, Dict, List, Optional

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)


class PredictionAPI:
    """API client for chatflow prediction (chat) operations.

    Args:
        client: Configured FlowiseClient instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def send_message(
        self,
        chatflow_id: str,
        question: str,
        chat_id: Optional[str] = None,
        uploads: Optional[List[Dict[str, Any]]] = None,
        override_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a message to a chatflow and get a prediction response.

        Args:
            chatflow_id: The saved chatflow identifier.
            question: User message text.
            chat_id: Optional conversation session ID for multi-turn chat.
                If not provided, a new UUID is generated.
            uploads: Optional list of file upload objects.
            override_config: Optional parameter overrides for the chatflow.

        Returns:
            Prediction response containing:
                - text: AI-generated response text
                - chatMessageId: Server-assigned message ID
                - sourceDocuments: Retrieved documents (if RAG flow)
                - usedTools: Tools invoked during generation
                - chatId: Conversation session ID
        """
        if chat_id is None:
            chat_id = str(uuid.uuid4())

        logger.info(
            "Sending prediction chatflow=%s chat_id=%s",
            chatflow_id,
            chat_id,
        )

        body: Dict[str, Any] = {
            "question": question,
            "chatId": chat_id,
        }
        if uploads:
            body["uploads"] = uploads
        if override_config:
            body["overrideConfig"] = override_config

        return self.client.post(
            f"/internal-prediction/{chatflow_id}", json=body
        )

    def send_message_public(
        self,
        chatflow_id: str,
        question: str,
        chat_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a message via the public (unauthenticated) prediction endpoint.

        This endpoint is available when a chatflow has isPublic=true.

        Args:
            chatflow_id: The chatflow identifier.
            question: User message text.
            chat_id: Optional conversation session ID.

        Returns:
            Prediction response (same structure as send_message).
        """
        if chat_id is None:
            chat_id = str(uuid.uuid4())

        logger.info(
            "Sending public prediction chatflow=%s", chatflow_id
        )

        body = {
            "question": question,
            "chatId": chat_id,
        }

        return self.client.post(
            f"/prediction/{chatflow_id}", json=body
        )
