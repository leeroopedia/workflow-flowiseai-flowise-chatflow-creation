#!/usr/bin/env python3
"""
List all chatflows on a Flowise server.

Usage:
    python scripts/list_chatflows.py
    python scripts/list_chatflows.py --base-url http://localhost:3000
    python scripts/list_chatflows.py --limit 50
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.config.settings import Settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Flowise server URL",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="API key for authentication",
    )
    parser.add_argument(
        "--page",
        type=int,
        default=1,
        help="Page number (default: 1)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Items per page (default: 20)",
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
    chatflows_api = ChatflowsAPI(client)

    result = chatflows_api.get_all(page=args.page, limit=args.limit)

    # Handle both list and dict response formats
    if isinstance(result, list):
        chatflows = result
        total = len(chatflows)
    else:
        chatflows = result.get("data", result) if isinstance(result, dict) else result
        total = result.get("total", len(chatflows)) if isinstance(result, dict) else len(chatflows)

    if not chatflows:
        print("No chatflows found.")
        return

    print(f"Chatflows (page {args.page}, {total} total):\n")
    print(f"{'ID':<40} {'Name':<30} {'Category'}")
    print("-" * 85)
    for cf in chatflows:
        cf_id = cf.get("id", "")
        name = cf.get("name", "Untitled")
        category = cf.get("category", "")
        print(f"{cf_id:<40} {name:<30} {category}")


if __name__ == "__main__":
    main()
