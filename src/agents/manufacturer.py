from typing import Dict, Any, List
from datetime import datetime, timedelta
from fastapi import FastAPI

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.agents.base import BaseAgent, console
from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType
)
from src.llm.service import ReasoningType


class ManufacturerAgent(BaseAgent):
    def __init__(self, name: str, port: int, region: str, product_type: str):
        facts = AgentFacts(
            name=name,
            role=AgentRole.MANUFACTURER,
            capabilities=["assembly", "quality_control", "customization", product_type],
            endpoint=f"http://localhost:{port}",
            region=region,
            compliance=["ISO9001", "ISO14001", "IATF16949"],
            certifications=["automotive_certified", "premium_manufacturer"],
            metadata={"product_type": product_type, "capacity_units_per_month": 500}
        )
        super().__init__(facts)
        self.production_orders: Dict[str, Dict] = {}
        self.component_requirements: Dict[str, List[str]] = self._init_requirements()
        self.port = port
    
    def _init_requirements(self) -> Dict[str, List[str]]:
        return {
            "ferrari_488": [
                "V8_engine_block", "turbocharger", "fuel_injector", "crankshaft",
                "camshaft", "piston_set", "ECU_unit", "infotainment_system",
                "instrument_cluster", "sensor_package", "wiring_harness", "battery_system",
                "carbon_fiber_body", "aluminum_frame", "suspension_kit", "brake_system",
                "wheel_set", "exhaust_system"
            ],
            "ferrari_sf90": [
                "V8_engine_block", "turbocharger", "fuel_injector", "crankshaft",
                "camshaft", "piston_set", "ECU_unit", "infotainment_system",
                "instrument_cluster", "sensor_package", "wiring_harness", "battery_system",
                "carbon_fiber_body", "aluminum_frame", "suspension_kit", "brake_system",
                "wheel_set", "exhaust_system"
            ]
        }
    
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        console.print(f"[cyan]{self.facts.name}[/cyan] received {message.intent.value}")
        
        if message.intent == IntentType.ORDER:
            return await self._handle_production_order(message)
        elif message.intent == IntentType.DISCOVER:
            return await self._handle_capability_inquiry(message)
        elif message.intent == IntentType.QUOTE_REQUEST:
            return await self._handle_assembly_quote(message)
        
        return {"status": "unknown_intent"}
    
    async def _handle_production_order(self, message: Message) -> Dict[str, Any]:
        order_data = message.payload
        order_id = f"PROD-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        product = order_data.get("product", "ferrari_488")
        quantity = order_data.get("quantity", 1)
        
        required_components = self.component_requirements.get(product, [])
        
        self.production_orders[order_id] = {
            "product": product,
            "quantity": quantity,
            "status": "pending_components",
            "required_components": required_components,
            "received_components": [],
            "created_at": datetime.utcnow().isoformat(),
            "estimated_completion": (datetime.utcnow() + timedelta(days=30)).isoformat()
        }
        
        console.print(f"[green]{self.facts.name}[/green] created production order {order_id}")
        return {
            "status": "production_order_created",
            "order_id": order_id,
            "required_components": required_components,
            "estimated_completion": self.production_orders[order_id]["estimated_completion"]
        }
    
    async def _handle_capability_inquiry(self, message: Message) -> Dict[str, Any]:
        return {
            "manufacturer": self.facts.name,
            "products": list(self.component_requirements.keys()),
            "capacity": self.facts.metadata.get("capacity_units_per_month"),
            "current_orders": len(self.production_orders)
        }
    
    async def _handle_assembly_quote(self, message: Message) -> Dict[str, Any]:
        product = message.payload.get("product", "ferrari_488")
        quantity = message.payload.get("quantity", 1)
        
        assembly_cost_per_unit = 50000
        
        if product in self.component_requirements:
            components = self.component_requirements[product]
            return {
                "manufacturer": self.facts.name,
                "product": product,
                "quantity": quantity,
                "assembly_cost_per_unit": assembly_cost_per_unit,
                "total_assembly_cost": assembly_cost_per_unit * quantity,
                "required_components": components,
                "lead_time_days": 30,
                "valid_until": (datetime.utcnow() + timedelta(days=14)).isoformat()
            }
        
        return {"status": "product_not_supported"}
    
    async def receive_components(self, order_id: str, components: List[str]) -> Dict[str, Any]:
        if order_id not in self.production_orders:
            return {"error": "order_not_found"}
        
        order = self.production_orders[order_id]
        order["received_components"].extend(components)
        
        missing = set(order["required_components"]) - set(order["received_components"])
        
        if not missing:
            order["status"] = "ready_for_assembly"
            console.print(f"[green]{self.facts.name}[/green] order {order_id} ready for assembly")
        else:
            console.print(f"[yellow]{self.facts.name}[/yellow] order {order_id} still waiting for {len(missing)} components")
        
        return {
            "order_id": order_id,
            "status": order["status"],
            "missing_components": list(missing)
        }
    
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered production planning and optimization."""
        decisions = []
        
        for order_id, order in self.production_orders.items():
            if order["status"] == "ready_for_assembly":
                decisions.append({
                    "action": "start_assembly",
                    "order_id": order_id,
                    "reason": "all_components_received",
                    "priority": "high"
                })
            elif order["status"] == "pending_components":
                missing = set(order["required_components"]) - set(order["received_components"])
                decisions.append({
                    "action": "request_components",
                    "order_id": order_id,
                    "missing": list(missing),
                    "reason": "components_pending"
                })
        
        production_analysis = await self.llm_reason(
            ReasoningType.QUALITY_ANALYSIS,
            {
                "production_orders": self.production_orders,
                "capacity": self.facts.metadata.get("capacity_units_per_month", 500),
                "pending_decisions": decisions
            },
            "Analyze production status and suggest optimizations for assembly scheduling and quality control."
        )
        
        return {
            "decisions": decisions,
            "timestamp": datetime.utcnow().isoformat(),
            "ai_optimization": production_analysis.get("content", ""),
            "ai_confidence": production_analysis.get("confidence", 0),
            "llm_available": self.llm.is_available
        }
    
    def create_app(self) -> FastAPI:
        app = FastAPI(title=f"Manufacturer Agent: {self.facts.name}")
        
        @app.get("/")
        async def root():
            return {"agent": self.facts.name, "role": "manufacturer", "status": "operational"}
        
        @app.post("/message")
        async def receive_message(message: dict):
            msg = Message(**message)
            return await self.handle_message(msg)
        
        @app.get("/products")
        async def get_products():
            return self.component_requirements
        
        @app.get("/orders")
        async def get_orders():
            return self.production_orders
        
        @app.post("/receive_components/{order_id}")
        async def receive_comps(order_id: str, components: List[str]):
            return await self.receive_components(order_id, components)
        
        return app


def create_manufacturer_agent() -> ManufacturerAgent:
    return ManufacturerAgent(
        name="Ferrari Manufacturing",
        port=8006,
        region="EU",
        product_type="luxury_automotive"
    )
