import asyncio
from datetime import datetime

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")

from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType,
    DiscoveryQuery, QuoteRequest, QuoteResponse
)
from src.graph.supply_graph import SupplyChainGraph, build_ferrari_supply_graph


class TestSchemas:
    def test_agent_facts_creation(self):
        agent = AgentFacts(
            name="Test Supplier",
            role=AgentRole.SUPPLIER,
            capabilities=["test_capability"],
            endpoint="http://localhost:8000",
            region="EU"
        )
        assert agent.name == "Test Supplier"
        assert agent.role == AgentRole.SUPPLIER
        assert "test_capability" in agent.capabilities
    
    def test_message_creation(self):
        message = Message(
            message_type=MessageType.REQUEST,
            intent=IntentType.QUOTE_REQUEST,
            sender_id="agent-1",
            receiver_id="agent-2",
            payload={"test": "data"}
        )
        assert message.sender_id == "agent-1"
        assert message.intent == IntentType.QUOTE_REQUEST
    
    def test_discovery_query(self):
        query = DiscoveryQuery(
            role=AgentRole.SUPPLIER,
            capabilities=["engine_components"],
            region="EU",
            min_reputation=0.8
        )
        assert query.role == AgentRole.SUPPLIER
        assert "engine_components" in query.capabilities
    
    def test_quote_request(self):
        request = QuoteRequest(
            components=[{"name": "engine", "quantity": 1}],
            quantity=1,
            destination="EU"
        )
        assert len(request.components) == 1
        assert request.destination == "EU"


class TestSupplyGraph:
    def test_graph_creation(self):
        graph = SupplyChainGraph()
        assert graph.graph.number_of_nodes() == 0
    
    def test_add_agent(self):
        graph = SupplyChainGraph()
        graph.add_agent(
            agent_id="test-001",
            name="Test Agent",
            role="supplier",
            region="EU",
            capabilities=["test"]
        )
        assert graph.graph.number_of_nodes() == 1
    
    def test_add_relationship(self):
        graph = SupplyChainGraph()
        graph.add_agent("a1", "Agent 1", "supplier", "EU", [])
        graph.add_agent("a2", "Agent 2", "manufacturer", "EU", [])
        graph.add_relationship("a1", "a2", "supplies")
        
        assert graph.graph.number_of_edges() == 1
    
    def test_ferrari_graph(self):
        graph = build_ferrari_supply_graph()
        assert graph.graph.number_of_nodes() > 0
        assert graph.graph.number_of_edges() > 0
    
    def test_bottleneck_detection(self):
        graph = build_ferrari_supply_graph()
        bottlenecks = graph.identify_bottlenecks()
        assert isinstance(bottlenecks, list)
    
    def test_risk_calculation(self):
        graph = build_ferrari_supply_graph()
        risk = graph.calculate_risk_concentration()
        assert "supplier_count" in risk
        assert "high_risk" in risk
    
    def test_graph_export(self):
        graph = build_ferrari_supply_graph()
        data = graph.to_dict()
        assert "nodes" in data
        assert "edges" in data
        assert "stats" in data


class TestAgentFunctionality:
    def test_supplier_inventory(self):
        from src.agents.supplier import ENGINE_COMPONENTS
        assert "V8_engine_block" in ENGINE_COMPONENTS
        assert ENGINE_COMPONENTS["V8_engine_block"]["unit_price"] > 0
    
    def test_manufacturer_requirements(self):
        from src.agents.manufacturer import ManufacturerAgent
        agent = ManufacturerAgent(
            name="Test Manufacturer",
            port=9000,
            region="EU",
            product_type="test"
        )
        reqs = agent.component_requirements
        assert "ferrari_488" in reqs
        assert len(reqs["ferrari_488"]) > 10


def run_tests():
    """Simple test runner"""
    print("Running tests...\n")
    
    test_classes = [TestSchemas, TestSupplyGraph, TestAgentFunctionality]
    total = 0
    passed = 0
    failed = 0
    
    for test_class in test_classes:
        print(f"\n{test_class.__name__}")
        print("-" * 40)
        
        instance = test_class()
        for method_name in dir(instance):
            if method_name.startswith("test_"):
                total += 1
                try:
                    getattr(instance, method_name)()
                    print(f"  ✓ {method_name}")
                    passed += 1
                except Exception as e:
                    print(f"  ✗ {method_name}: {e}")
                    failed += 1
    
    print(f"\n{'='*40}")
    print(f"Total: {total} | Passed: {passed} | Failed: {failed}")
    
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
