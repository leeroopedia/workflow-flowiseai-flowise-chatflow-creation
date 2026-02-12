#!/usr/bin/env python3
"""
Test an existing chatflow by sending messages interactively.

Connects to a saved chatflow and starts an interactive chat session
for testing the AI pipeline end-to-end.

Usage:
    python scripts/test_chatflow.py CHATFLOW_ID
    python scripts/test_chatflow.py CHATFLOW_ID --message "What is AI?"
    python scripts/test_chatflow.py CHATFLOW_ID --base-url http://localhost:3000
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.api.prediction import PredictionAPI
from src.config.settings import Settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def interactive_chat(prediction_api: PredictionAPI, chatflow_id: str) -> None:
    """Run an interactive chat session with a chatflow.

    Args:
        prediction_api: Configured PredictionAPI instance.
        chatflow_id: The chatflow to test.
    """
    import uuid

    chat_id = str(uuid.uuid4())
    print("\nInteractive chat session started.")
    print("Type 'quit' or 'exit' to end the session.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSession ended.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            print("Session ended.")
            break

        try:
            response = prediction_api.send_message(
                chatflow_id=chatflow_id,
                question=user_input,
                chat_id=chat_id,
            )
            text = response.get("text", "(no response)")
            print(f"\nAssistant: {text}\n")

            # Show additional info if present
            sources = response.get("sourceDocuments", [])
            if sources:
                print(f"  [{len(sources)} source document(s) retrieved]")
            tools = response.get("usedTools", [])
            if tools:
                tool_names = [t.get("tool", "unknown") for t in tools]
                print(f"  [Tools used: {', '.join(tool_names)}]")
            print()

        except Exception as e:
            logger.error("Prediction failed: %s", e)
            print(f"\nError: {e}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "chatflow_id",
        type=str,
        help="ID of the chatflow to test",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Flowise server URL (default: from env or http://localhost:3000)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="API key for authentication",
    )
    parser.add_argument(
        "--message", "-m",
        type=str,
        help="Send a single message instead of interactive mode",
    )

    args = parser.parse_args()

    settings = Settings.from_env()
    if args.base_url:
        settings.base_url = args.base_url
    if args.api_key:
        settings.api_key = args.api_key

    client = FlowiseClient(
        base_url=settings.base_url,
        api_key=settings.api_key,
        username=settings.username,
        password=settings.password,
        timeout=settings.timeout,
    )

    # Verify chatflow exists
    chatflows_api = ChatflowsAPI(client)
    try:
        chatflow = chatflows_api.get(args.chatflow_id)
        chatflow_name = chatflow.get("name", "Unknown")
        logger.info("Connected to chatflow: %s (%s)", chatflow_name, args.chatflow_id)
    except Exception as e:
        logger.error("Failed to fetch chatflow %s: %s", args.chatflow_id, e)
        sys.exit(1)

    prediction_api = PredictionAPI(client)

    if args.message:
        # Single message mode
        response = prediction_api.send_message(
            chatflow_id=args.chatflow_id,
            question=args.message,
        )
        print(response.get("text", "(no response)"))
    else:
        # Interactive mode
        print(f"Chatflow: {chatflow_name} ({args.chatflow_id})")
        interactive_chat(prediction_api, args.chatflow_id)


if __name__ == "__main__":
    main()
