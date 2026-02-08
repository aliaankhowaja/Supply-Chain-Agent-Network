from typing import Dict, Any, List
from datetime import datetime, timedelta
from fastapi import FastAPI
import random

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.agents.base import BaseAgent, console
from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType,
    DiscoveryQuery, QuoteRequest, QuoteResponse
)
from src.llm.service import ReasoningType


class SupplierAgent(BaseAgent):
    def __init__(
        self,
        name: str,
        port: int,
        region: str,
        specialization: str,
        inventory: Dict[str, Dict[str, Any]]
    ):
        facts = AgentFacts(
            name=name,
            role=AgentRole.SUPPLIER,
            capabilities=[specialization, "quote", "fulfill", "track"],
            endpoint=f"http://localhost:{port}",
            region=region,
            compliance=["ISO9001", "CE"],
            certifications=[f"{specialization}_certified"],
            metadata={"specialization": specialization}
        )
        super().__init__(facts)
        self.inventory = inventory
        self.orders: Dict[str, Dict] = {}
        self.port = port
    
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        console.print(f"[cyan]{self.facts.name}[/cyan] received {message.intent.value}")
        
        if message.intent == IntentType.QUOTE_REQUEST:
            return await self._handle_quote_request(message)
        elif message.intent == IntentType.ORDER:
            return await self._handle_order(message)
        elif message.intent == IntentType.NEGOTIATE:
            return await self._handle_negotiation(message)
        
        return {"status": "unknown_intent"}
    
    async def _handle_quote_request(self, message: Message) -> Dict[str, Any]:
        request = QuoteRequest(**message.payload)
        available_components = []
        total_price = 0.0
        max_lead_time = 0
        
        for comp in request.components:
            comp_name = comp.get("name", "")
            if comp_name in self.inventory:
                inv = self.inventory[comp_name]
                qty = min(comp.get("quantity", 1), inv.get("available", 0))
                if qty > 0:
                    price = inv["unit_price"] * qty
                    available_components.append({
                        "name": comp_name,
                        "quantity": qty,
                        "unit_price": inv["unit_price"],
                        "total_price": price
                    })
                    total_price += price
                    max_lead_time = max(max_lead_time, inv.get("lead_time_days", 7))
        
        if not available_components:
            return {"status": "no_available_components", "supplier": self.facts.name}
        
        quote = QuoteResponse(
            request_id=request.request_id,
            supplier_id=self.facts.agent_id,
            components=available_components,
            unit_price=total_price / len(available_components),
            total_price=total_price,
            lead_time_days=max_lead_time,
            valid_until=datetime.utcnow() + timedelta(days=7),
            terms={"payment": "net30", "warranty": "12_months"}
        )
        
        console.print(f"[green]{self.facts.name}[/green] generated quote: ${total_price:.2f}")
        return {"status": "quote_generated", "quote": quote.model_dump(mode="json")}
    
    async def _handle_order(self, message: Message) -> Dict[str, Any]:
        order_data = message.payload
        order_id = order_data.get("order_id")
        
        for comp in order_data.get("components", []):
            comp_name = comp.get("name")
            if comp_name in self.inventory:
                self.inventory[comp_name]["available"] -= comp.get("quantity", 0)
        
        self.orders[order_id] = {
            "status": "confirmed",
            "components": order_data.get("components"),
            "created_at": datetime.utcnow().isoformat(),
            "estimated_ship": (datetime.utcnow() + timedelta(days=3)).isoformat()
        }
        
        console.print(f"[green]{self.facts.name}[/green] confirmed order {order_id}")
        return {"status": "order_confirmed", "order_id": order_id, "details": self.orders[order_id]}
    
    async def _handle_negotiation(self, message: Message) -> Dict[str, Any]:
        """AI-powered negotiation handling."""
        proposed_price = message.payload.get("proposed_price", 0)
        original_price = message.payload.get("original_price", proposed_price)
        component = message.payload.get("component", "unknown")
        
        negotiation_analysis = await self.llm_reason(
            ReasoningType.PRICE_NEGOTIATION,
            {
                "proposed_price": proposed_price,
                "original_price": original_price,
                "component": component,
                "our_min_margin": 0.15,
                "market_position": "premium_supplier",
                "inventory_status": self.inventory
            },
            "Should we accept this offer, counter, or reject? Consider our margins and market position."
        )
        
        if negotiation_analysis.get("confidence", 0) > 0.6:
            structured = negotiation_analysis.get("structured", {})
            ai_min = structured.get("minimum_acceptable", original_price * 0.85)
            min_acceptable = max(ai_min, original_price * 0.80)  # Never go below 80%
        else:
            min_acceptable = original_price * 0.85
        
        if proposed_price >= min_acceptable:
            console.print(f"[green]{self.facts.name} AI accepts negotiation[/green]")
            return {
                "status": "accepted",
                "final_price": proposed_price,
                "message": f"{self.facts.name} accepts the negotiated price",
                "ai_reasoning": negotiation_analysis.get("content", "Price within acceptable range")
            }
        else:
            counter = (proposed_price + original_price) / 2
            if negotiation_analysis.get("structured", {}).get("counter_offer"):
                counter = negotiation_analysis["structured"]["counter_offer"]
            
            console.print(f"[yellow]{self.facts.name} AI counters at ${counter:.2f}[/yellow]")
            return {
                "status": "counter",
                "counter_price": counter,
                "message": f"{self.facts.name} proposes ${counter:.2f}",
                "ai_reasoning": negotiation_analysis.get("content", "Counter-offer based on margin requirements")
            }
    
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered reasoning for inventory and pricing decisions."""
        decisions = []
        
        for comp_name, inv in self.inventory.items():
            if inv["available"] < inv.get("reorder_point", 10):
                decisions.append({
                    "action": "reorder",
                    "component": comp_name,
                    "reason": "inventory_low",
                    "priority": "high" if inv["available"] < 5 else "medium"
                })
        
        strategic_analysis = await self.llm_reason(
            ReasoningType.DEMAND_FORECAST,
            {
                "inventory": self.inventory,
                "current_orders": self.orders,
                "specialization": self.facts.metadata.get("specialization")
            },
            "Analyze inventory levels and suggest optimal stocking and pricing strategies."
        )
        
        return {
            "decisions": decisions,
            "timestamp": datetime.utcnow().isoformat(),
            "ai_strategy": strategic_analysis.get("content", ""),
            "ai_confidence": strategic_analysis.get("confidence", 0),
            "llm_available": self.llm.is_available
        }
    
    def create_app(self) -> FastAPI:
        app = FastAPI(title=f"Supplier Agent: {self.facts.name}")
        
        @app.get("/")
        async def root():
            return {"agent": self.facts.name, "role": "supplier", "status": "operational"}
        
        @app.post("/message")
        async def receive_message(message: dict):
            msg = Message(**message)
            return await self.handle_message(msg)
        
        @app.get("/inventory")
        async def get_inventory():
            return self.inventory
        
        @app.get("/orders")
        async def get_orders():
            return self.orders
        
        return app


ENGINE_COMPONENTS = {
    "V8_engine_block": {"unit_price": 15000, "available": 50, "lead_time_days": 14, "reorder_point": 10},
    "turbocharger": {"unit_price": 3500, "available": 100, "lead_time_days": 7, "reorder_point": 20},
    "fuel_injector": {"unit_price": 450, "available": 500, "lead_time_days": 3, "reorder_point": 100},
    "crankshaft": {"unit_price": 2800, "available": 75, "lead_time_days": 10, "reorder_point": 15},
    "camshaft": {"unit_price": 1200, "available": 120, "lead_time_days": 5, "reorder_point": 25},
    "piston_set": {"unit_price": 800, "available": 200, "lead_time_days": 4, "reorder_point": 40},
}

ELECTRONICS_COMPONENTS = {
    "ECU_unit": {"unit_price": 2200, "available": 80, "lead_time_days": 7, "reorder_point": 15},
    "infotainment_system": {"unit_price": 4500, "available": 60, "lead_time_days": 10, "reorder_point": 12},
    "instrument_cluster": {"unit_price": 1800, "available": 100, "lead_time_days": 5, "reorder_point": 20},
    "sensor_package": {"unit_price": 950, "available": 300, "lead_time_days": 3, "reorder_point": 60},
    "wiring_harness": {"unit_price": 1500, "available": 150, "lead_time_days": 6, "reorder_point": 30},
    "battery_system": {"unit_price": 3200, "available": 90, "lead_time_days": 8, "reorder_point": 18},
}

CHASSIS_COMPONENTS = {
    "carbon_fiber_body": {"unit_price": 45000, "available": 25, "lead_time_days": 21, "reorder_point": 5},
    "aluminum_frame": {"unit_price": 12000, "available": 40, "lead_time_days": 14, "reorder_point": 8},
    "suspension_kit": {"unit_price": 6500, "available": 80, "lead_time_days": 7, "reorder_point": 15},
    "brake_system": {"unit_price": 8000, "available": 100, "lead_time_days": 5, "reorder_point": 20},
    "wheel_set": {"unit_price": 12000, "available": 60, "lead_time_days": 10, "reorder_point": 12},
    "exhaust_system": {"unit_price": 4500, "available": 90, "lead_time_days": 6, "reorder_point": 18},
}


def create_engine_supplier() -> SupplierAgent:
    return SupplierAgent(
        name="PowerTrain Industries",
        port=8002,
        region="EU",
        specialization="engine_components",
        inventory=ENGINE_COMPONENTS.copy()
    )


def create_electronics_supplier() -> SupplierAgent:
    return SupplierAgent(
        name="TechDrive Electronics",
        port=8003,
        region="APAC",
        specialization="electronics",
        inventory=ELECTRONICS_COMPONENTS.copy()
    )


def create_chassis_supplier() -> SupplierAgent:
    return SupplierAgent(
        name="BodyWorks Italia",
        port=8004,
        region="EU",
        specialization="chassis_body",
        inventory=CHASSIS_COMPONENTS.copy()
    )
