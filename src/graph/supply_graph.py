from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
import networkx as nx
import json


@dataclass
class GraphNode:
    id: str
    name: str
    node_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    

@dataclass
class GraphEdge:
    source: str
    target: str
    edge_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    weight: float = 1.0


class SupplyChainGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.message_flows: List[Dict] = []
        self.timeline: List[Dict] = []
    
    def add_agent(
        self,
        agent_id: str,
        name: str,
        role: str,
        region: str,
        capabilities: List[str],
        **properties
    ):
        self.graph.add_node(
            agent_id,
            name=name,
            node_type="agent",
            role=role,
            region=region,
            capabilities=capabilities,
            **properties
        )
    
    def add_facility(
        self,
        facility_id: str,
        name: str,
        facility_type: str,
        location: str,
        **properties
    ):
        self.graph.add_node(
            facility_id,
            name=name,
            node_type="facility",
            facility_type=facility_type,
            location=location,
            **properties
        )
    
    def add_component(
        self,
        component_id: str,
        name: str,
        category: str,
        **properties
    ):
        self.graph.add_node(
            component_id,
            name=name,
            node_type="component",
            category=category,
            **properties
        )
    
    def add_relationship(
        self,
        source_id: str,
        target_id: str,
        relationship_type: str,
        weight: float = 1.0,
        **properties
    ):
        self.graph.add_edge(
            source_id,
            target_id,
            edge_type=relationship_type,
            weight=weight,
            **properties
        )
    
    def record_message(
        self,
        sender_id: str,
        receiver_id: str,
        message_type: str,
        timestamp: Optional[datetime] = None
    ):
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        self.message_flows.append({
            "sender": sender_id,
            "receiver": receiver_id,
            "type": message_type,
            "timestamp": timestamp.isoformat()
        })
        
        self.add_relationship(
            sender_id,
            receiver_id,
            "communication",
            message_type=message_type
        )
    
    def find_suppliers_for_component(self, component_name: str) -> List[str]:
        suppliers = []
        for node_id, data in self.graph.nodes(data=True):
            if data.get("role") == "supplier":
                caps = data.get("capabilities", [])
                if any(component_name.lower() in c.lower() for c in caps):
                    suppliers.append(node_id)
        return suppliers
    
    def get_supply_path(self, source_id: str, target_id: str) -> List[str]:
        try:
            return nx.shortest_path(self.graph, source_id, target_id)
        except nx.NetworkXNoPath:
            return []
    
    def get_all_paths(self, source_id: str, target_id: str, max_paths: int = 5) -> List[List[str]]:
        try:
            paths = list(nx.all_simple_paths(self.graph, source_id, target_id, cutoff=10))
            return paths[:max_paths]
        except nx.NetworkXNoPath:
            return []
    
    def identify_bottlenecks(self) -> List[Tuple[str, float]]:
        """Identify potential bottlenecks based on betweenness centrality"""
        centrality = nx.betweenness_centrality(self.graph)
        sorted_nodes = sorted(centrality.items(), key=lambda x: x[1], reverse=True)
        return sorted_nodes[:10]
    
    def identify_critical_nodes(self) -> List[Tuple[str, int]]:
        """Find critical nodes by their degree (connections)"""
        degrees = [(n, d) for n, d in self.graph.degree()]
        return sorted(degrees, key=lambda x: x[1], reverse=True)[:10]
    
    def calculate_risk_concentration(self) -> Dict[str, Any]:
        """Calculate risk concentration metrics"""
        suppliers = [n for n, d in self.graph.nodes(data=True) if d.get("role") == "supplier"]
        regions = {}
        
        for s in suppliers:
            region = self.graph.nodes[s].get("region", "unknown")
            regions[region] = regions.get(region, 0) + 1
        
        total = len(suppliers) if suppliers else 1
        concentration = {r: c/total for r, c in regions.items()}
        
        return {
            "supplier_count": len(suppliers),
            "regional_distribution": regions,
            "concentration_ratios": concentration,
            "high_risk": any(c > 0.5 for c in concentration.values())
        }
    
    def get_dependency_tree(self, product_id: str) -> Dict[str, Any]:
        """Get full dependency tree for a product"""
        dependencies = {"id": product_id, "children": []}
        
        for successor in self.graph.successors(product_id):
            child = self.get_dependency_tree(successor)
            dependencies["children"].append(child)
        
        return dependencies
    
    def to_dict(self) -> Dict[str, Any]:
        """Export graph as dictionary for visualization"""
        nodes = []
        for node_id, data in self.graph.nodes(data=True):
            nodes.append({
                "id": node_id,
                **data
            })
        
        edges = []
        for source, target, data in self.graph.edges(data=True):
            edges.append({
                "source": source,
                "target": target,
                **data
            })
        
        return {
            "nodes": nodes,
            "edges": edges,
            "message_flows": self.message_flows,
            "stats": {
                "node_count": self.graph.number_of_nodes(),
                "edge_count": self.graph.number_of_edges(),
                "bottlenecks": self.identify_bottlenecks()[:5],
                "risk": self.calculate_risk_concentration()
            }
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)
    
    def to_cytoscape(self) -> Dict[str, Any]:
        """Export for Cytoscape.js visualization"""
        elements = []
        
        for node_id, data in self.graph.nodes(data=True):
            elements.append({
                "data": {"id": node_id, **data},
                "group": "nodes"
            })
        
        for idx, (source, target, data) in enumerate(self.graph.edges(data=True)):
            elements.append({
                "data": {
                    "id": f"e{idx}",
                    "source": source,
                    "target": target,
                    **data
                },
                "group": "edges"
            })
        
        return {"elements": elements}
    
    def to_plotly(self) -> Dict[str, Any]:
        """Generate data for Plotly network visualization"""
        pos = nx.spring_layout(self.graph, k=2, iterations=50)
        
        edge_x, edge_y = [], []
        for edge in self.graph.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        node_x, node_y, node_text, node_color = [], [], [], []
        color_map = {
            "procurement": "#FF6B6B",
            "supplier": "#4ECDC4",
            "logistics": "#45B7D1",
            "manufacturer": "#96CEB4",
            "retailer": "#DDA0DD"
        }
        
        for node in self.graph.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            data = self.graph.nodes[node]
            node_text.append(f"{data.get('name', node)}<br>Role: {data.get('role', 'unknown')}")
            node_color.append(color_map.get(data.get("role", ""), "#888"))
        
        return {
            "edge_trace": {"x": edge_x, "y": edge_y},
            "node_trace": {
                "x": node_x,
                "y": node_y,
                "text": node_text,
                "color": node_color
            }
        }


def build_ferrari_supply_graph() -> SupplyChainGraph:
    """Build a sample supply chain graph for Ferrari production"""
    graph = SupplyChainGraph()
    
    graph.add_agent("proc-001", "AutoProcure AI", "procurement", "GLOBAL", 
                    ["sourcing", "negotiation", "coordination"])
    
    graph.add_agent("sup-engine", "PowerTrain Industries", "supplier", "EU",
                    ["engine_components"], specialization="engines")
    graph.add_agent("sup-electronics", "TechDrive Electronics", "supplier", "APAC",
                    ["electronics"], specialization="electronics")
    graph.add_agent("sup-chassis", "BodyWorks Italia", "supplier", "EU",
                    ["chassis_body"], specialization="chassis")
    
    graph.add_agent("log-001", "GlobalFreight Solutions", "logistics", "GLOBAL",
                    ["shipping", "tracking", "customs"])
    
    graph.add_agent("mfg-001", "Ferrari Manufacturing", "manufacturer", "EU",
                    ["assembly", "quality_control"])
    
    graph.add_agent("ret-001", "Ferrari Maranello Dealership", "retailer", "EU",
                    ["sales", "customer_service"])
    
    components = [
        ("V8_engine_block", "engine"), ("turbocharger", "engine"),
        ("ECU_unit", "electronics"), ("infotainment_system", "electronics"),
        ("carbon_fiber_body", "chassis"), ("suspension_kit", "chassis")
    ]
    
    for comp_id, category in components:
        graph.add_component(f"comp-{comp_id}", comp_id, category)
    
    graph.add_relationship("proc-001", "sup-engine", "procurement", cost_factor=1.0)
    graph.add_relationship("proc-001", "sup-electronics", "procurement", cost_factor=1.1)
    graph.add_relationship("proc-001", "sup-chassis", "procurement", cost_factor=0.95)
    
    graph.add_relationship("sup-engine", "log-001", "ships_via")
    graph.add_relationship("sup-electronics", "log-001", "ships_via")
    graph.add_relationship("sup-chassis", "log-001", "ships_via")
    
    graph.add_relationship("log-001", "mfg-001", "delivers_to")
    graph.add_relationship("mfg-001", "ret-001", "supplies")
    
    graph.add_relationship("sup-engine", "comp-V8_engine_block", "provides")
    graph.add_relationship("sup-engine", "comp-turbocharger", "provides")
    graph.add_relationship("sup-electronics", "comp-ECU_unit", "provides")
    graph.add_relationship("sup-electronics", "comp-infotainment_system", "provides")
    graph.add_relationship("sup-chassis", "comp-carbon_fiber_body", "provides")
    graph.add_relationship("sup-chassis", "comp-suspension_kit", "provides")
    
    return graph
