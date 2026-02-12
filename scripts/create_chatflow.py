#!/usr/bin/env python3
"""
Create a chatflow on Flowise from a YAML configuration.

Executes the full chatflow creation workflow:
1. Connect to Flowise server
2. Fetch available node definitions
3. Build the chatflow graph (add nodes, configure, connect)
4. Save the chatflow to the server
5. Optionally test with a chat message

Usage:
    python scripts/create_chatflow.py --config config/default.yaml
    python scripts/create_chatflow.py --base-url http://localhost:3000 --name "My Bot"
    python scripts/create_chatflow.py --config config/default.yaml --test "Hello!"
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.api.prediction import PredictionAPI
from src.canvas.graph import ChatflowGraph
from src.config.settings import Settings
from src.nodes.registry import NodeRegistry
from src.api.nodes import NodesAPI

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_chatflow_config(config_path: str) -> dict:
    """Load chatflow configuration from a YAML file."""
    import yaml

    with open(config_path) as f:
        return yaml.safe_load(f)


def build_graph(
    registry: NodeRegistry,
    chatflow_config: dict,
) -> ChatflowGraph:
    """Build a ChatflowGraph from a configuration dictionary.

    Args:
        registry: Node registry with available component definitions.
        chatflow_config: Configuration with 'nodes' and 'connections' keys.

    Returns:
        Populated ChatflowGraph ready for serialization.
    """
    graph = ChatflowGraph()
    nodes_config = chatflow_config.get("nodes", [])
    connections_config = chatflow_config.get("connections", [])

    # Add nodes
    node_id_map: dict[str, str] = {}
    x_offset = 100
    for i, node_conf in enumerate(nodes_config):
        name = node_conf["name"]
        definition = registry.find_by_name(name)
        if definition is None:
            logger.error("Node not found in registry: %s", name)
            logger.info(
                "Available nodes: %s",
                ", ".join(n["name"] for n in registry.search(name)[:5]),
            )
            sys.exit(1)

        position = (x_offset + i * 400, 200)
        node_id = graph.add_node(definition, position=position)
        node_id_map[name] = node_id

        # Configure parameters
        for param_name, value in node_conf.get("params", {}).items():
            graph.configure_node(node_id, param_name, value)

        logger.info("Added node: %s -> %s", name, node_id)

    # Connect nodes
    for conn in connections_config:
        source_name = conn["source"]
        target_name = conn["target"]
        target_input = conn["target_input"]

        source_id = node_id_map.get(source_name)
        target_id = node_id_map.get(target_name)

        if source_id is None:
            logger.error("Connection source not found: %s", source_name)
            sys.exit(1)
        if target_id is None:
            logger.error("Connection target not found: %s", target_name)
            sys.exit(1)

        graph.connect(
            source_id,
            target_id,
            target_input,
            source_output=conn.get("source_output"),
        )
        logger.info("Connected: %s -> %s.%s", source_name, target_name, target_input)

    return graph


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        help="Flowise server URL (overrides config file)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="API key for authentication (overrides config file)",
    )
    parser.add_argument(
        "--name",
        type=str,
        help="Chatflow name (overrides config file)",
    )
    parser.add_argument(
        "--test",
        type=str,
        help="If provided, send this message to test the chatflow after creation",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build the graph and print the flow data without saving to server",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load configuration
    config = load_chatflow_config(args.config)
    server_config = config.get("server", {})
    chatflow_config = config.get("chatflow", {})

    # Apply CLI overrides
    base_url = args.base_url or server_config.get("base_url", "http://localhost:3000")
    api_key = args.api_key or server_config.get("api_key")
    chatflow_name = args.name or chatflow_config.get("name", "Untitled Chatflow")

    if args.dry_run:
        logger.info("DRY RUN: Building graph without server connection")
        # In dry-run mode, use mock node definitions
        graph = ChatflowGraph()
        for i, node_conf in enumerate(chatflow_config.get("nodes", [])):
            mock_def = {
                "name": node_conf["name"],
                "label": node_conf["name"],
                "type": node_conf["name"],
                "baseClasses": [node_conf["name"]],
                "inputs": [
                    {"name": k, "type": "string", "label": k, "default": str(v)}
                    for k, v in node_conf.get("params", {}).items()
                ],
            }
            node_id = graph.add_node(mock_def, position=(100 + i * 400, 200))
            for param_name, value in node_conf.get("params", {}).items():
                graph.configure_node(node_id, param_name, value)

        print(graph.to_json())
        return

    # Connect to Flowise
    logger.info("Connecting to Flowise at %s", base_url)
    client = FlowiseClient(base_url=base_url, api_key=api_key)

    # Step 1: Fetch node definitions
    logger.info("Step 1: Fetching available node definitions...")
    nodes_api = NodesAPI(client)
    registry = NodeRegistry(nodes_api)
    registry.load()
    logger.info("Loaded %d node definitions", len(registry.all_nodes))

    # Steps 2-5: Build the chatflow graph
    logger.info("Steps 2-5: Building chatflow graph...")
    graph = build_graph(registry, chatflow_config)

    # Step 6: Save the chatflow
    logger.info("Step 6: Saving chatflow '%s'...", chatflow_name)
    chatflows_api = ChatflowsAPI(client)
    result = chatflows_api.create(
        name=chatflow_name,
        flow_data=graph.serialize(),
    )
    chatflow_id = result.get("id")
    logger.info("Chatflow saved with id=%s", chatflow_id)

    # Step 7: Test (optional)
    if args.test and chatflow_id:
        logger.info("Step 7: Testing chatflow with message: %s", args.test)
        prediction_api = PredictionAPI(client)
        response = prediction_api.send_message(chatflow_id, args.test)
        print("\n--- Chat Response ---")
        print(response.get("text", "(no response)"))
        if response.get("sourceDocuments"):
            print(f"\nSource documents: {len(response['sourceDocuments'])}")

    print(f"\nChatflow created successfully!")
    print(f"  ID:   {chatflow_id}")
    print(f"  Name: {chatflow_name}")
    print(f"  URL:  {base_url}/canvas/{chatflow_id}")


if __name__ == "__main__":
    main()
