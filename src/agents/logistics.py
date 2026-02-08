from typing import Dict, Any, List
from datetime import datetime, timedelta
from fastapi import FastAPI
import random

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.agents.base import BaseAgent, console
from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType,
    LogisticsRequest, LogisticsQuote
)
from src.llm.service import ReasoningType


class LogisticsAgent(BaseAgent):
    def __init__(self, name: str, port: int, region: str):
        facts = AgentFacts(
            name=name,
            role=AgentRole.LOGISTICS,
            capabilities=["shipping", "tracking", "customs", "warehousing", "express"],
            endpoint=f"http://localhost:{port}",
            region=region,
            compliance=["IATA", "IMO", "C-TPAT"],
            certifications=["ISO28000", "AEO"],
            metadata={"fleet_size": 500, "coverage": ["EU", "APAC", "NA"]}
        )
        super().__init__(facts)
        self.shipments: Dict[str, Dict] = {}
        self.routes = self._init_routes()
        self.port = port
    
    def _init_routes(self) -> Dict[str, Dict]:
        return {
            "EU-EU": {"base_cost": 500, "days": 2, "carrier": "Road Express"},
            "EU-NA": {"base_cost": 3500, "days": 8, "carrier": "Atlantic Shipping"},
            "EU-APAC": {"base_cost": 4200, "days": 14, "carrier": "Global Freight"},
            "APAC-EU": {"base_cost": 4000, "days": 12, "carrier": "Pacific Lines"},
            "APAC-NA": {"base_cost": 3800, "days": 10, "carrier": "TransPacific"},
            "NA-EU": {"base_cost": 3200, "days": 7, "carrier": "Atlantic Express"},
            "NA-APAC": {"base_cost": 4500, "days": 12, "carrier": "Pacific Cargo"},
        }
    
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        console.print(f"[cyan]{self.facts.name}[/cyan] received {message.intent.value}")
        
        if message.intent == IntentType.LOGISTICS_REQUEST:
            return await self._handle_logistics_request(message)
        elif message.intent == IntentType.ORDER:
            return await self._handle_shipment_order(message)
        elif message.intent == IntentType.DISCOVER:
            return await self._handle_route_inquiry(message)
        
        return {"status": "unknown_intent"}
    
    async def _handle_logistics_request(self, message: Message) -> Dict[str, Any]:
        request = LogisticsRequest(**message.payload)
        
        route_key = f"{request.origin}-{request.destination}"
        route = self.routes.get(route_key)
        
        if not route:
            for key in self.routes:
                if request.origin in key and request.destination in key:
                    route = self.routes[key]
                    route_key = key
                    break
        
        if not route:
            route = {"base_cost": 5000, "days": 15, "carrier": "Custom Route"}
        
        cargo = request.cargo_details
        weight_factor = 1 + (cargo.get("weight_kg", 100) / 1000) * 0.5
        volume_factor = 1 + (cargo.get("volume_m3", 1) / 10) * 0.3
        
        if "fragile" in request.special_requirements:
            weight_factor *= 1.2
        if "express" in request.special_requirements:
            route["days"] = max(2, route["days"] // 2)
            weight_factor *= 1.5
        
        total_cost = route["base_cost"] * weight_factor * volume_factor
        
        quote = LogisticsQuote(
            request_id=request.request_id,
            provider_id=self.facts.agent_id,
            route=[request.origin, route_key, request.destination],
            estimated_days=route["days"],
            cost=round(total_cost, 2),
            carrier=route["carrier"],
            tracking_available=True
        )
        
        console.print(f"[green]{self.facts.name}[/green] quote: ${total_cost:.2f}, {route['days']} days")
        return {"status": "quote_generated", "quote": quote.model_dump(mode="json")}
    
    async def _handle_shipment_order(self, message: Message) -> Dict[str, Any]:
        shipment_data = message.payload
        shipment_id = f"SHIP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}"
        
        self.shipments[shipment_id] = {
            "status": "confirmed",
            "origin": shipment_data.get("origin"),
            "destination": shipment_data.get("destination"),
            "cargo": shipment_data.get("cargo_details"),
            "created_at": datetime.utcnow().isoformat(),
            "estimated_delivery": (
                datetime.utcnow() + timedelta(days=shipment_data.get("estimated_days", 7))
            ).isoformat(),
            "tracking_events": [
                {"event": "order_received", "timestamp": datetime.utcnow().isoformat()}
            ]
        }
        
        console.print(f"[green]{self.facts.name}[/green] created shipment {shipment_id}")
        return {
            "status": "shipment_created",
            "shipment_id": shipment_id,
            "details": self.shipments[shipment_id]
        }
    
    async def _handle_route_inquiry(self, message: Message) -> Dict[str, Any]:
        origin = message.payload.get("origin")
        destination = message.payload.get("destination")
        
        available_routes = []
        for route_key, route_info in self.routes.items():
            if origin in route_key or destination in route_key:
                available_routes.append({
                    "route": route_key,
                    "carrier": route_info["carrier"],
                    "typical_days": route_info["days"]
                })
        
        return {"available_routes": available_routes}
    
    async def track_shipment(self, shipment_id: str) -> Dict[str, Any]:
        if shipment_id not in self.shipments:
            return {"error": "shipment_not_found"}
        return self.shipments[shipment_id]
    
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered logistics optimization and route planning."""
        decisions = []
        
        for ship_id, shipment in self.shipments.items():
            if shipment["status"] == "in_transit":
                decisions.append({
                    "action": "monitor",
                    "shipment_id": ship_id,
                    "reason": "active_shipment"
                })
            elif shipment["status"] == "confirmed":
                decisions.append({
                    "action": "dispatch",
                    "shipment_id": ship_id,
                    "reason": "ready_for_pickup"
                })
        
        logistics_analysis = await self.llm_reason(
            ReasoningType.LOGISTICS_OPTIMIZATION,
            {
                "active_shipments": self.shipments,
                "available_routes": self.routes,
                "fleet_size": self.facts.metadata.get("fleet_size", 500)
            },
            "Analyze current shipments and suggest route optimizations, consolidation opportunities, and capacity planning."
        )
        
        return {
            "decisions": decisions,
            "timestamp": datetime.utcnow().isoformat(),
            "ai_optimization": logistics_analysis.get("content", ""),
            "ai_confidence": logistics_analysis.get("confidence", 0),
            "route_recommendations": logistics_analysis.get("structured", {}).get("recommendations", []),
            "llm_available": self.llm.is_available
        }
    
    def create_app(self) -> FastAPI:
        app = FastAPI(title=f"Logistics Agent: {self.facts.name}")
        
        @app.get("/")
        async def root():
            return {"agent": self.facts.name, "role": "logistics", "status": "operational"}
        
        @app.post("/message")
        async def receive_message(message: dict):
            msg = Message(**message)
            return await self.handle_message(msg)
        
        @app.get("/routes")
        async def get_routes():
            return self.routes
        
        @app.get("/shipments")
        async def get_shipments():
            return self.shipments
        
        @app.get("/track/{shipment_id}")
        async def track(shipment_id: str):
            return await self.track_shipment(shipment_id)
        
        return app


def create_logistics_agent() -> LogisticsAgent:
    return LogisticsAgent(
        name="GlobalFreight Solutions",
        port=8005,
        region="GLOBAL"
    )
