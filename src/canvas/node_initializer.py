"""
Node initialization logic.

Mirrors the initNode function from packages/ui/src/utils/genericHelper.js.
Handles creating properly structured node objects from server-provided
node definitions, including input classification and default value assignment.
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Input types that are rendered as configurable parameters (not connection anchors)
PARAMETER_TYPES = frozenset({
    "asyncOptions",
    "asyncMultiOptions",
    "options",
    "multiOptions",
    "array",
    "datagrid",
    "string",
    "number",
    "boolean",
    "password",
    "json",
    "code",
    "date",
    "file",
    "folder",
    "tabs",
    "conditionFunction",
})


class NodeInitializer:
    """Initializes node definitions into canvas-ready node objects.

    This mirrors the logic from Flowise's genericHelper.js initNode function.
    It classifies inputs into parameters (configurable fields) and anchors
    (connection handles), assigns default values, and structures outputs.
    """

    @staticmethod
    def get_unique_node_id(
        node_name: str, existing_nodes: List[Dict[str, Any]]
    ) -> str:
        """Generate a unique node ID by appending an incrementing suffix.

        Args:
            node_name: Base component name (e.g., "chatOpenAI").
            existing_nodes: List of already-placed nodes.

        Returns:
            Unique ID like "chatOpenAI_0", "chatOpenAI_1", etc.
        """
        existing_ids = {n.get("id", "") for n in existing_nodes}
        suffix = 0
        while f"{node_name}_{suffix}" in existing_ids:
            suffix += 1
        return f"{node_name}_{suffix}"

    @staticmethod
    def init_node(
        node_data: Dict[str, Any],
        node_id: str,
    ) -> Dict[str, Any]:
        """Initialize a node definition into a canvas-ready node object.

        Classifies each input as either a parameter (configurable in the UI)
        or an anchor (connection handle), assigns default values, and builds
        output anchor definitions.

        Args:
            node_data: Raw node definition from the server's /nodes endpoint.
            node_id: Unique node ID to assign.

        Returns:
            Initialized node data dictionary with:
                - id: Assigned node ID
                - inputAnchors: Connection handle inputs
                - inputParams: Configurable parameter inputs
                - inputs: Default values for all inputs
                - outputAnchors: Output connection handles
                - outputs: Default output selection values
        """
        import copy
        node = copy.deepcopy(node_data)

        input_anchors: List[Dict[str, Any]] = []
        input_params: List[Dict[str, Any]] = []

        # Classify inputs
        for inp in node.get("inputs", []):
            enriched = {
                **inp,
                "id": f"{node_id}-input-{inp['name']}-{inp['type']}",
            }
            if inp["type"] in PARAMETER_TYPES:
                input_params.append(enriched)
            else:
                input_anchors.append(enriched)

        # Handle credential input
        if node.get("credential"):
            cred = node["credential"]
            cred_input = {
                **cred,
                "id": f"{node_id}-input-{cred['name']}-{cred['type']}",
            }
            input_params.insert(0, cred_input)

        # Build output anchors
        output_anchors = _build_output_anchors(node, node_id)

        # Set default input values
        default_inputs: Dict[str, Any] = {}
        for inp in node.get("inputs", []):
            default_inputs[inp["name"]] = inp.get("default", "")

        # Set default output values
        default_outputs: Dict[str, Any] = {}
        for anchor in output_anchors:
            if anchor.get("type") == "options" and anchor.get("options"):
                default_outputs[anchor["name"]] = anchor["options"][0]["name"]
            elif "name" in anchor:
                default_outputs[anchor["name"]] = anchor["name"]

        node["id"] = node_id
        node["inputAnchors"] = input_anchors
        node["inputParams"] = input_params
        node["inputs"] = default_inputs
        node["outputAnchors"] = output_anchors
        node["outputs"] = default_outputs
        if node.get("credential"):
            node["credential"] = ""

        logger.debug("Initialized node id=%s type=%s", node_id, node.get("name"))
        return node


def _build_output_anchors(
    node_data: Dict[str, Any], node_id: str
) -> List[Dict[str, Any]]:
    """Build output anchor definitions from a node definition.

    Args:
        node_data: Raw node definition.
        node_id: Assigned node ID.

    Returns:
        List of output anchor objects.
    """
    if node_data.get("hideOutput"):
        return []

    outputs = node_data.get("outputs", [])
    if outputs and isinstance(outputs, list) and len(outputs) > 0:
        # Check if outputs have baseClasses (standard chatflow format)
        if any("baseClasses" in o for o in outputs):
            options = []
            for output in outputs:
                base_classes = output.get("baseClasses", [])
                base_str = "|".join(base_classes) if len(base_classes) > 1 else (base_classes[0] if base_classes else "")
                type_str = " | ".join(base_classes) if len(base_classes) > 1 else (base_classes[0] if base_classes else "")
                options.append({
                    "id": f"{node_id}-output-{output['name']}-{base_str}",
                    "name": output["name"],
                    "label": output.get("label", output["name"]),
                    "description": output.get("description", ""),
                    "type": type_str,
                })
            return [{
                "name": "output",
                "label": "Output",
                "type": "options",
                "description": outputs[0].get("description", ""),
                "options": options,
                "default": outputs[0]["name"],
            }]

    # Fallback: single output based on node's baseClasses
    base_classes = node_data.get("baseClasses", [])
    return [{
        "id": f"{node_id}-output-{node_data['name']}-{'|'.join(base_classes)}",
        "name": node_data["name"],
        "label": node_data.get("type", node_data["name"]),
        "description": node_data.get("description", ""),
        "type": " | ".join(base_classes),
    }]
