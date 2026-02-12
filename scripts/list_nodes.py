#!/usr/bin/env python3
"""
List available Flowise component nodes.

Browse the component catalog to discover node types you can use
when building chatflows.

Usage:
    python scripts/list_nodes.py
    python scripts/list_nodes.py --category "Chat Models"
    python scripts/list_nodes.py --search "openai"
    python scripts/list_nodes.py --categories
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.nodes import NodesAPI
from src.config.settings import Settings
from src.nodes.registry import NodeRegistry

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
        help="Flowise server URL (default: from env or http://localhost:3000)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="API key for authentication",
    )
    parser.add_argument(
        "--category",
        type=str,
        help="Filter nodes by category",
    )
    parser.add_argument(
        "--search",
        type=str,
        help="Search nodes by name, label, or description",
    )
    parser.add_argument(
        "--categories",
        action="store_true",
        help="List all available categories",
    )
    parser.add_argument(
        "--detail",
        type=str,
        help="Show detailed info for a specific node by name",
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
    nodes_api = NodesAPI(client)
    registry = NodeRegistry(nodes_api)

    if args.categories:
        categories = registry.list_categories()
        print(f"Available categories ({len(categories)}):\n")
        for cat in categories:
            count = len(registry.find_by_category(cat))
            print(f"  {cat} ({count} nodes)")
        return

    if args.detail:
        node = registry.find_by_name(args.detail)
        if node is None:
            print(f"Node not found: {args.detail}")
            sys.exit(1)
        print(f"Node: {node.get('label', node['name'])}")
        print(f"  Name:        {node['name']}")
        print(f"  Category:    {node.get('category', 'N/A')}")
        print(f"  Description: {node.get('description', 'N/A')}")
        print(f"  Base Classes: {', '.join(node.get('baseClasses', []))}")
        inputs = node.get("inputs", [])
        if inputs:
            print(f"\n  Inputs ({len(inputs)}):")
            for inp in inputs:
                required = " (required)" if not inp.get("optional", False) else ""
                default = f" [default: {inp['default']}]" if inp.get("default") else ""
                print(f"    - {inp['name']} ({inp['type']}){required}{default}")
                if inp.get("description"):
                    print(f"      {inp['description']}")
        outputs = node.get("outputs", [])
        if outputs:
            print(f"\n  Outputs ({len(outputs)}):")
            for out in outputs:
                print(f"    - {out.get('name', 'N/A')} ({out.get('label', '')})")
        return

    if args.search:
        nodes = registry.search(args.search)
    elif args.category:
        nodes = registry.find_by_category(args.category)
    else:
        nodes = registry.all_nodes

    if not nodes:
        print("No nodes found.")
        return

    print(f"Found {len(nodes)} nodes:\n")
    print(f"{'Name':<30} {'Category':<20} {'Description'}")
    print("-" * 90)
    for node in nodes:
        name = node.get("name", "")
        category = node.get("category", "")
        desc = node.get("description", "")
        if len(desc) > 40:
            desc = desc[:37] + "..."
        print(f"{name:<30} {category:<20} {desc}")


if __name__ == "__main__":
    main()
