from typing import Dict, Any, List
from datetime import datetime, timedelta
from fastapi import FastAPI

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.agents.base import BaseAgent, console
from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType, DiscoveryQuery
)
from src.llm.service import ReasoningType


class RetailerAgent(BaseAgent):
    def __init__(self, name: str, port: int, region: str):
        facts = AgentFacts(
            name=name,
            role=AgentRole.RETAILER,
            capabilities=["sales", "customer_service", "inventory", "marketing"],
            endpoint=f"http://localhost:{port}",
            region=region,
            compliance=["consumer_protection", "data_privacy"],
            certifications=["authorized_dealer"],
            metadata={"sales_channel": "premium", "customer_base": 5000}
        )
        super().__init__(facts)
        self.catalog: Dict[str, Dict] = self._init_catalog()
        self.customer_orders: Dict[str, Dict] = {}
        self.inventory: Dict[str, int] = {}
        self.port = port
    
    def _init_catalog(self) -> Dict[str, Dict]:
        return {
            "ferrari_488": {
                "name": "Ferrari 488 GTB",
                "base_price": 330000,
                "configurations": ["standard", "sport", "luxury"],
                "delivery_time_weeks": 12
            },
            "ferrari_sf90": {
                "name": "Ferrari SF90 Stradale",
                "base_price": 507000,
                "configurations": ["standard", "assetto_fiorano"],
                "delivery_time_weeks": 16
            }
        }
    
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        console.print(f"[cyan]{self.facts.name}[/cyan] received {message.intent.value}")
        
        if message.intent == IntentType.ORDER:
            return await self._handle_customer_order(message)
        elif message.intent == IntentType.DISCOVER:
            return await self._handle_catalog_inquiry(message)
        elif message.intent == IntentType.SHIPMENT_UPDATE:
            return await self._handle_shipment_update(message)
        
        return {"status": "unknown_intent"}
    
    async def _handle_customer_order(self, message: Message) -> Dict[str, Any]:
        customer_id = message.payload.get("customer_id", "anonymous")
        product = message.payload.get("product")
        configuration = message.payload.get("configuration", "standard")
        
        if product not in self.catalog:
            return {"status": "product_not_found"}
        
        order_id = f"CUST-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        catalog_item = self.catalog[product]
        
        self.customer_orders[order_id] = {
            "customer_id": customer_id,
            "product": product,
            "product_name": catalog_item["name"],
            "configuration": configuration,
            "price": catalog_item["base_price"],
            "status": "pending_procurement",
            "created_at": datetime.utcnow().isoformat(),
            "estimated_delivery": (
                datetime.utcnow() + timedelta(weeks=catalog_item["delivery_time_weeks"])
            ).isoformat()
        }
        
        console.print(f"[green]{self.facts.name}[/green] created customer order {order_id}")
        return {
            "status": "order_received",
            "order_id": order_id,
            "product": catalog_item["name"],
            "estimated_delivery": self.customer_orders[order_id]["estimated_delivery"]
        }
    
    async def _handle_catalog_inquiry(self, message: Message) -> Dict[str, Any]:
        return {
            "retailer": self.facts.name,
            "catalog": self.catalog
        }
    
    async def _handle_shipment_update(self, message: Message) -> Dict[str, Any]:
        order_id = message.payload.get("order_id")
        status = message.payload.get("status")
        
        if order_id in self.customer_orders:
            self.customer_orders[order_id]["status"] = status
            return {"status": "updated", "order_id": order_id}
        
        return {"status": "order_not_found"}
    
    async def initiate_procurement(self, order_id: str) -> Dict[str, Any]:
        if order_id not in self.customer_orders:
            return {"error": "order_not_found"}
        
        order = self.customer_orders[order_id]
        procurement_agents = await self.discover(DiscoveryQuery(role=AgentRole.PROCUREMENT))
        
        if not procurement_agents:
            return {"error": "no_procurement_agent_found"}
        
        procurement = procurement_agents[0]
        
        message = self.create_message(
            intent=IntentType.ORDER,
            payload={
                "product": order["product"],
                "quantity": 1,
                "customer_order_id": order_id,
                "destination": self.facts.region
            },
            receiver_id=procurement.agent_id
        )
        
        result = await self.send_message(procurement.endpoint, message)
        
        if result:
            order["status"] = "procurement_initiated"
            order["procurement_details"] = result
        
        return result
    
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered customer service and demand forecasting."""
        decisions = []
        
        for order_id, order in self.customer_orders.items():
            if order["status"] == "pending_procurement":
                decisions.append({
                    "action": "initiate_procurement",
                    "order_id": order_id,
                    "reason": "customer_order_pending",
                    "priority": "high"
                })
        
        demand_analysis = await self.llm_reason(
            ReasoningType.DEMAND_FORECAST,
            {
                "catalog": self.catalog,
                "customer_orders": self.customer_orders,
                "customer_base": self.facts.metadata.get("customer_base", 5000),
                "region": self.facts.region
            },
            "Analyze customer order patterns and provide demand forecast for the next quarter. Suggest inventory and marketing strategies."
        )
        
        return {
            "decisions": decisions,
            "timestamp": datetime.utcnow().isoformat(),
            "ai_forecast": demand_analysis.get("content", ""),
            "ai_confidence": demand_analysis.get("confidence", 0),
            "llm_available": self.llm.is_available
        }
    
    def create_app(self) -> FastAPI:
        app = FastAPI(title=f"Retailer Agent: {self.facts.name}")
        
        @app.get("/")
        async def root():
            return {"agent": self.facts.name, "role": "retailer", "status": "operational"}
        
        @app.post("/message")
        async def receive_message(message: dict):
            msg = Message(**message)
            return await self.handle_message(msg)
        
        @app.get("/catalog")
        async def get_catalog():
            return self.catalog
        
        @app.get("/orders")
        async def get_orders():
            return self.customer_orders
        
        @app.post("/order")
        async def place_order(request: dict):
            msg = Message(
                message_type=MessageType.REQUEST,
                intent=IntentType.ORDER,
                sender_id="customer",
                payload=request
            )
            return await self._handle_customer_order(msg)
        
        return app


def create_retailer_agent() -> RetailerAgent:
    return RetailerAgent(
        name="Ferrari Maranello Dealership",
        port=8007,
        region="EU"
    )
