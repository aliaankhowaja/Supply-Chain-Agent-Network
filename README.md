# One Click AI - Supply Chain Agent Network

A NANDA-inspired multi-agent supply chain coordination system that demonstrates how AI agents can autonomously orchestrate complex procurement, logistics, and manufacturing operations.

## Features

### Hero Feature 1: Agent-Native Supply Network
- Lightweight agent registry with AgentFacts metadata
- Semantic discovery queries (capabilities, regions, compliance)
- Dynamic agent registration and health monitoring

### Hero Feature 2: Interoperable Coordination
- MCP/A2A-style message schemas
- Cross-framework agent interoperability
- Coordination cascade execution
- Network Coordination Reports

### Hero Feature 3: Supply Graph Intelligence
- Dynamic supply chain graph modeling
- Real-time visualization dashboard
- Dependency analysis and bottleneck detection
- Risk heatmaps and coordination timelines

### Hero Feature 4: LLM-Powered
- **Smart Supplier Selection**: AI analyzes quotes considering price, quality, lead time, and risk factors
- **Intelligent Negotiation**: LLM-powered negotiation strategies for optimal pricing
- **Risk Assessment**: AI-driven supply chain risk analysis with mitigation recommendations
- **Demand Forecasting**: Intelligent demand prediction and inventory optimization
- **Logistics Optimization**: AI-optimized routing and carrier selection
- **Natural Language Reasoning**: Agents explain their decisions in human-readable format

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_API_KEY` | "" | Your Google AI API key |
| `LLM_MODEL` | gemini-2.0-flash | Model to use (gemini-2.0-flash, gemini-1.5-pro, gemini-1.5-flash) |
| `LLM_TEMPERATURE` | 0.7 | Creativity level (0.0-1.0) |
| `LLM_ENABLED` | true | Enable/disable LLM features |
| `LLM_FALLBACK_ENABLED` | true | Use rule-based fallback if LLM fails |

**Note**: The system works without an API key using rule-based fallback logic, but LLM features provide significantly more intelligent decisions.

## Quick Start

```bash
# Create and activate virtual environment
python3 -m venv oca
source oca/bin/activate  # On Linux/macOS
# or: oca\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Start the registry service
python -m src.registry.server

# Start all agents (in a new terminal, activate venv first)
python -m src.launcher

# Open the visualization dashboard (in a new terminal, activate venv first)
streamlit run src/visualization/dashboard.py
```

## Demo: "Buy a Ferrari in One Click"

```bash
python -m src.demo.ferrari_procurement
```

This demo simulates procuring all components needed to assemble a Ferrari, demonstrating:
- Automatic supplier discovery
- Multi-tier sourcing
- Logistics coordination
- Contract negotiation
- Risk assessment

## Project Structure

```
src/
├── registry/           # Agent registry service
├── agents/             # Individual agent implementations
│   ├── base.py         # Base agent class with LLM integration
│   ├── procurement.py  # AI-powered procurement agent
│   ├── supplier.py     # Intelligent supplier agents
│   ├── logistics.py    # Smart logistics agent
│   ├── manufacturer.py # AI-enhanced manufacturer agent
│   ├── retailer.py     # Intelligent retailer agent
│   └── langgraph_risk_agent.py  # LangGraph + LLM risk assessment
├── llm/                # LLM intelligence module
│   ├── __init__.py     # Module exports
│   └── service.py      # LLM service with reasoning types
├── coordination/       # Message schemas and protocols
├── graph/              # Supply graph modeling
├── visualization/      # Streamlit dashboard
└── demo/               # Demo scenarios
```