# Flowise Chatflow Creation

> Python SDK for programmatically building, configuring, and testing AI chatflows on the Flowise platform.

## Overview

### What is this?

A Python toolkit that automates the creation of AI chatflows in [Flowise](https://github.com/FlowiseAI/Flowise). Instead of manually dragging nodes on a canvas, you define chatflow pipelines in code or YAML configuration and the SDK handles node initialization, parameter configuration, connection wiring, and server persistence through the Flowise REST API.

### Why use this?

Building chatflows through the Flowise web UI works well for one-off experimentation, but becomes tedious when you need to:

- Create many similar chatflows with minor variations (different models, prompts, or tools)
- Version-control your chatflow definitions alongside application code
- Automate chatflow provisioning in CI/CD pipelines
- Programmatically test chatflows after creation

This SDK provides a Python interface to the same API endpoints that the Flowise web UI uses, giving you full control over the 7-step chatflow creation workflow.

### When to use this?

Use this workflow when you need to create conversational AI pipelines in Flowise without using the web UI. This applies to:

**Example use cases:**
- Scripted creation of chatflows for different departments or tenants
- Automated testing of chatflow configurations across model variants
- Infrastructure-as-code provisioning of Flowise chatflows
- Building custom tooling on top of the Flowise platform

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Flowise instance (see [Flowise docs](https://docs.flowiseai.com) for setup)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-flowiseai-flowise-chatflow-creation.git
cd workflow-flowiseai-flowise-chatflow-creation
pip install -r requirements.txt
```

### Basic Usage

```bash
# List available node types from your Flowise server
python scripts/list_nodes.py --base-url http://localhost:3000

# Create a chatflow from the default YAML config
python scripts/create_chatflow.py --config config/default.yaml

# Test a chatflow interactively
python scripts/test_chatflow.py <chatflow-id>

# Dry-run: build a graph and print the JSON without saving
python scripts/create_chatflow.py --config config/default.yaml --dry-run
```

---

## Project Structure

```
workflow-flowiseai-flowise-chatflow-creation/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default chatflow configuration
├── src/
│   ├── __init__.py
│   ├── api/                       # Flowise REST API clients
│   │   ├── __init__.py
│   │   ├── client.py              # Base HTTP client with auth
│   │   ├── chatflows.py           # Chatflow CRUD operations
│   │   ├── nodes.py               # Node definition fetching
│   │   └── prediction.py          # Chat/prediction endpoints
│   ├── canvas/                    # Graph construction logic
│   │   ├── __init__.py
│   │   ├── graph.py               # ChatflowGraph builder
│   │   └── node_initializer.py    # Node initialization (mirrors genericHelper.js)
│   ├── nodes/                     # Node discovery and registry
│   │   ├── __init__.py
│   │   └── registry.py            # Cached node catalog with search
│   └── config/                    # Configuration management
│       ├── __init__.py
│       └── settings.py            # Settings from env/YAML/constructor
├── scripts/                       # CLI entry points
│   ├── create_chatflow.py         # Create chatflow from config
│   ├── list_chatflows.py          # List existing chatflows
│   ├── list_nodes.py              # Browse available node types
│   └── test_chatflow.py           # Interactive chat testing
├── examples/
│   └── simple_chatflow.py         # Programmatic usage example
└── tests/
    ├── test_graph.py              # Graph and node initializer tests
    └── test_settings.py           # Configuration tests
```

**Why this structure?** The workflow is an API client/SDK, so the code is organized by responsibility: `api/` handles HTTP communication, `canvas/` handles graph construction logic (mirroring Flowise's frontend), `nodes/` provides a discovery layer, and `config/` manages settings. Scripts in `scripts/` serve as CLI entry points that compose these modules.

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLOWISE_BASE_URL` | Flowise server URL | `http://localhost:3000` |
| `FLOWISE_API_KEY` | API key for authenticated access | (none) |
| `FLOWISE_USERNAME` | Basic auth username | (none) |
| `FLOWISE_PASSWORD` | Basic auth password | (none) |
| `FLOWISE_TIMEOUT` | HTTP timeout in seconds | `30` |

### YAML Configuration

Copy `config/default.yaml` and customize:

```yaml
server:
  base_url: "http://localhost:3000"
  api_key: "your-api-key"

chatflow:
  name: "My RAG Chatflow"
  nodes:
    - name: "chatOpenAI"
      params:
        modelName: "gpt-4o-mini"
        temperature: 0.7
    - name: "bufferMemory"
      params:
        sessionId: ""
  connections:
    - source: "bufferMemory"
      target: "chatOpenAI"
      target_input: "memory"
```

---

## Detailed Usage

### Step-by-Step: The 7-Step Chatflow Creation Workflow

This SDK automates the same workflow that Flowise's web UI executes:

| Step | Web UI Action | SDK Equivalent |
|------|--------------|----------------|
| 1. Navigate to Chatflows | Open chatflows page | `ChatflowsAPI.get_all()` |
| 2. Create New Canvas | Click "Add New" | `ChatflowGraph()` |
| 3. Add Nodes | Drag from palette | `graph.add_node(definition)` |
| 4. Configure Parameters | Edit node fields | `graph.configure_node(id, param, value)` |
| 5. Connect Nodes | Drag handles | `graph.connect(source, target, input)` |
| 6. Save Chatflow | Click Save | `ChatflowsAPI.create(name, flow_data)` |
| 7. Test with Chat | Send message | `PredictionAPI.send_message(id, question)` |

### Programmatic Usage

```python
from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.api.nodes import NodesAPI
from src.api.prediction import PredictionAPI
from src.canvas.graph import ChatflowGraph
from src.nodes.registry import NodeRegistry

# Connect
client = FlowiseClient(base_url="http://localhost:3000")

# Discover nodes
registry = NodeRegistry(NodesAPI(client))
registry.load()

# Build graph
graph = ChatflowGraph()
llm_id = graph.add_node(registry.find_by_name("chatOpenAI"), position=(400, 200))
graph.configure_node(llm_id, "modelName", "gpt-4o-mini")
mem_id = graph.add_node(registry.find_by_name("bufferMemory"), position=(100, 200))
graph.connect(mem_id, llm_id, "memory")

# Save
chatflows = ChatflowsAPI(client)
result = chatflows.create("My Bot", graph.serialize())

# Test
prediction = PredictionAPI(client)
response = prediction.send_message(result["id"], "Hello!")
print(response["text"])
```

### CLI Scripts

**Create a chatflow:**
```bash
python scripts/create_chatflow.py --config config/default.yaml --name "Production Bot"
python scripts/create_chatflow.py --config config/default.yaml --test "Hello!"
python scripts/create_chatflow.py --config config/default.yaml --dry-run
```

**Browse available nodes:**
```bash
python scripts/list_nodes.py --categories
python scripts/list_nodes.py --category "Chat Models"
python scripts/list_nodes.py --search "openai"
python scripts/list_nodes.py --detail chatOpenAI
```

**List existing chatflows:**
```bash
python scripts/list_chatflows.py --limit 50
```

**Test a chatflow interactively:**
```bash
python scripts/test_chatflow.py <chatflow-id>
python scripts/test_chatflow.py <chatflow-id> --message "What is AI?"
```

---

## Development

### Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

### Code Style

The codebase uses type hints throughout and follows standard Python conventions. All public functions include docstrings with Args/Returns documentation.

---

## References

- [Flowise GitHub Repository](https://github.com/FlowiseAI/Flowise)
- [Flowise Documentation](https://docs.flowiseai.com)
- [Flowise API Reference](https://docs.flowiseai.com/api-reference)

---

## License

MIT
