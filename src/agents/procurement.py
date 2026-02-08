from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI
import asyncio
import httpx

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.agents.base import BaseAgent, console
from src.coordination.schemas import (
    AgentFacts, AgentRole, Message, MessageType, IntentType,
    DiscoveryQuery, QuoteRequest, QuoteResponse, LogisticsRequest,
    CoordinationReport, Order
)
from src.config import REGISTRY_URL, DEFAULT_TIMEOUT
from src.llm.service import ReasoningType


class ProcurementAgent(BaseAgent):
    def __init__(self, name: str, port: int, region: str):
        facts = AgentFacts(
            name=name,
            role=AgentRole.PROCUREMENT,
            capabilities=["sourcing", "negotiation", "coordination", "risk_assessment"],
            endpoint=f"http://localhost:{port}",
            region=region,
            compliance=["SOX", "GDPR"],
            certifications=["procurement_specialist"],
            metadata={"autonomous": True, "max_budget": 1000000}
        )
        super().__init__(facts)
        self.active_procurements: Dict[str, Dict] = {}
        self.coordination_reports: List[CoordinationReport] = []
        self.port = port
    
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        console.print(f"[cyan]{self.facts.name}[/cyan] received {message.intent.value}")
        
        if message.intent == IntentType.ORDER:
            return await self._initiate_procurement(message)
        elif message.intent == IntentType.QUOTE_RESPONSE:
            return await self._process_quote(message)
        
        return {"status": "unknown_intent"}
    
    async def execute_one_click_purchase(
        self,
        product: str,
        quantity: int = 1,
        destination: str = "EU",
        max_budget: Optional[float] = None
    ) -> CoordinationReport:
        """Execute complete procurement cascade for a product"""
        console.print(f"\n[bold magenta]{'='*60}[/bold magenta]")
        console.print(f"[bold magenta]ONE CLICK PURCHASE: {product} x{quantity}[/bold magenta]")
        console.print(f"[bold magenta]{'='*60}[/bold magenta]\n")
        
        procurement_id = f"PROC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        self.active_procurements[procurement_id] = {
            "product": product,
            "quantity": quantity,
            "destination": destination,
            "status": "initiated",
            "discovery_paths": [],
            "quotes": [],
            "orders": [],
            "logistics": [],
            "negotiations": [],
            "timeline": [{"event": "initiated", "timestamp": datetime.utcnow().isoformat()}]
        }
        
        proc = self.active_procurements[procurement_id]
        
        console.print("[bold cyan]Step 1: Discovering Manufacturer...[/bold cyan]")
        manufacturers = await self.discover(DiscoveryQuery(
            role=AgentRole.MANUFACTURER,
            capabilities=["luxury_automotive"]
        ))
        
        if not manufacturers:
            return self._create_error_report(procurement_id, "No manufacturers found")
        
        manufacturer = manufacturers[0]
        proc["discovery_paths"].append({
            "step": "manufacturer_discovery",
            "found": manufacturer.name,
            "endpoint": manufacturer.endpoint
        })
        proc["timeline"].append({"event": "manufacturer_found", "timestamp": datetime.utcnow().isoformat()})
        
        console.print(f"[green]Found manufacturer: {manufacturer.name}[/green]")
        
        console.print("\n[bold cyan]Step 2: Getting Component Requirements...[/bold cyan]")
        assembly_quote = await self._request_assembly_quote(manufacturer, product, quantity)
        
        if not assembly_quote or "required_components" not in assembly_quote:
            return self._create_error_report(procurement_id, "Failed to get component requirements")
        
        required_components = assembly_quote["required_components"]
        console.print(f"[green]Need {len(required_components)} component types[/green]")
        
        console.print("\n[bold cyan]Step 3: Discovering Suppliers...[/bold cyan]")
        suppliers = await self.discover(DiscoveryQuery(role=AgentRole.SUPPLIER))
        
        if not suppliers:
            return self._create_error_report(procurement_id, "No suppliers found")
        
        for s in suppliers:
            proc["discovery_paths"].append({
                "step": "supplier_discovery",
                "found": s.name,
                "capabilities": s.capabilities,
                "endpoint": s.endpoint
            })
        
        console.print(f"[green]Found {len(suppliers)} suppliers[/green]")
        
        console.print("\n[bold cyan]Step 4: Requesting Quotes from Suppliers...[/bold cyan]")
        all_quotes = []
        component_coverage = {}
        
        for supplier in suppliers:
            quote_result = await self._request_supplier_quote(
                supplier,
                required_components,
                quantity,
                destination
            )
            if quote_result and "quote" in quote_result:
                quote = quote_result["quote"]
                all_quotes.append(quote)
                for comp in quote.get("components", []):
                    comp_name = comp["name"]
                    if comp_name not in component_coverage:
                        component_coverage[comp_name] = []
                    component_coverage[comp_name].append({
                        "supplier": supplier.name,
                        "supplier_id": supplier.agent_id,
                        "price": comp["total_price"],
                        "quote": quote
                    })
        
        proc["quotes"] = all_quotes
        proc["timeline"].append({"event": "quotes_received", "timestamp": datetime.utcnow().isoformat()})
        
        console.print("\n[bold cyan]Step 5: Selecting Best Suppliers (AI-Powered)...[/bold cyan]")
        selected_orders = []
        total_component_cost = 0
        
        for comp_name, options in component_coverage.items():
            if options:
                selection_decision = await self.intelligent_decide(
                    "supplier_selection",
                    {
                        "component": comp_name,
                        "options": options,
                        "requirements": {
                            "quality_priority": "high",
                            "delivery_urgency": "medium",
                            "budget_constraint": max_budget
                        }
                    },
                    options
                )
                
                if selection_decision.get("confidence", 0) > 0.6:
                    structured = selection_decision.get("decision", {})
                    if isinstance(structured, dict) and "selected" in structured:
                        best = structured["selected"]
                    else:
                        best = min(options, key=lambda x: x["price"])
                else:
                    best = min(options, key=lambda x: x["price"])
                
                selected_orders.append({
                    "component": comp_name,
                    "supplier": best["supplier"],
                    "supplier_id": best["supplier_id"],
                    "price": best["price"],
                    "ai_confidence": selection_decision.get("confidence", 0)
                })
                total_component_cost += best["price"]
                console.print(f"  {comp_name}: {best['supplier']} @ ${best['price']:.2f} (AI conf: {selection_decision.get('confidence', 0):.0%})")
        
        console.print("\n[bold cyan]Step 6: AI-Powered Price Negotiation...[/bold cyan]")
        negotiations = []
        for order in selected_orders[:3]:
            supplier = next((s for s in suppliers if s.agent_id == order["supplier_id"]), None)
            if supplier:
                negotiation_analysis = await self.analyze_negotiation(
                    offer={"price": order["price"], "component": order["component"]},
                    constraints={"max_budget": max_budget, "min_acceptable_discount": 0.05},
                    history=[]
                )
                
                target_discount = 0.1 if negotiation_analysis.get("confidence", 0) > 0.7 else 0.05
                proposed_price = order["price"] * (1 - target_discount)
                
                negotiation_result = await self._negotiate_price(
                    supplier,
                    order["price"],
                    proposed_price
                )
                if negotiation_result:
                    negotiations.append({
                        "component": order["component"],
                        "original_price": order["price"],
                        "ai_strategy": negotiation_analysis.get("reasoning", "Standard negotiation"),
                        "result": negotiation_result
                    })
                    if negotiation_result.get("status") == "accepted":
                        savings = order["price"] - negotiation_result.get("final_price", order["price"])
                        order["price"] = negotiation_result.get("final_price", order["price"])
                        total_component_cost -= savings
                        console.print(f"  [green]Saved ${savings:.2f} on {order['component']}[/green]")
        
        proc["negotiations"] = negotiations
        proc["timeline"].append({"event": "negotiations_complete", "timestamp": datetime.utcnow().isoformat()})
        
        console.print("\n[bold cyan]Step 7: Discovering Logistics Providers...[/bold cyan]")
        logistics_providers = await self.discover(DiscoveryQuery(role=AgentRole.LOGISTICS))
        
        logistics_quotes = []
        if logistics_providers:
            logistics = logistics_providers[0]
            proc["discovery_paths"].append({
                "step": "logistics_discovery",
                "found": logistics.name,
                "endpoint": logistics.endpoint
            })
            
            console.print(f"[green]Found logistics provider: {logistics.name}[/green]")
            
            console.print("\n[bold cyan]Step 8: Getting Logistics Quotes...[/bold cyan]")
            for supplier in suppliers:
                logi_quote = await self._request_logistics_quote(
                    logistics,
                    supplier.region,
                    destination,
                    {"weight_kg": 500 * quantity, "volume_m3": 5 * quantity}
                )
                if logi_quote and "quote" in logi_quote:
                    logistics_quotes.append(logi_quote["quote"])
        
        proc["logistics"] = logistics_quotes
        total_logistics_cost = sum(q.get("cost", 0) for q in logistics_quotes)
        
        assembly_cost = assembly_quote.get("total_assembly_cost", 50000 * quantity)
        total_cost = total_component_cost + total_logistics_cost + assembly_cost
        
        max_lead_time = max([q.get("lead_time_days", 14) for q in all_quotes] + [30])
        max_shipping = max([q.get("estimated_days", 14) for q in logistics_quotes] + [14])
        total_timeline = max_lead_time + max_shipping + 30
        
        proc["status"] = "planned"
        proc["timeline"].append({"event": "planning_complete", "timestamp": datetime.utcnow().isoformat()})
        
        console.print(f"\n[bold green]{'='*60}[/bold green]")
        console.print(f"[bold green]PROCUREMENT PLAN COMPLETE[/bold green]")
        console.print(f"[bold green]{'='*60}[/bold green]")
        console.print(f"Total Component Cost: ${total_component_cost:,.2f}")
        console.print(f"Total Logistics Cost: ${total_logistics_cost:,.2f}")
        console.print(f"Assembly Cost: ${assembly_cost:,.2f}")
        console.print(f"[bold]TOTAL COST: ${total_cost:,.2f}[/bold]")
        console.print(f"Estimated Timeline: {total_timeline} days")
        
        report = CoordinationReport(
            intent=f"One-click purchase: {product} x{quantity}",
            discovery_paths=proc["discovery_paths"],
            agents_involved=[m.name for m in manufacturers] + [s.name for s in suppliers] + 
                           [l.name for l in logistics_providers],
            message_exchanges=proc["timeline"],
            negotiations=proc["negotiations"],
            final_execution_plan={
                "product": product,
                "quantity": quantity,
                "manufacturer": manufacturer.name,
                "component_orders": selected_orders,
                "logistics_plan": logistics_quotes,
                "assembly_cost": assembly_cost,
                "delivery_destination": destination
            },
            total_cost=total_cost,
            estimated_timeline_days=total_timeline,
            risk_assessment=self._assess_risks(proc)
        )
        
        self.coordination_reports.append(report)
        return report
    
    async def _request_assembly_quote(
        self,
        manufacturer: AgentFacts,
        product: str,
        quantity: int
    ) -> Optional[Dict]:
        message = self.create_message(
            intent=IntentType.QUOTE_REQUEST,
            payload={"product": product, "quantity": quantity},
            receiver_id=manufacturer.agent_id
        )
        return await self.send_message(manufacturer.endpoint, message)
    
    async def _request_supplier_quote(
        self,
        supplier: AgentFacts,
        components: List[str],
        quantity: int,
        destination: str
    ) -> Optional[Dict]:
        request = QuoteRequest(
            components=[{"name": c, "quantity": quantity} for c in components],
            quantity=quantity,
            destination=destination
        )
        message = self.create_message(
            intent=IntentType.QUOTE_REQUEST,
            payload=request.model_dump(mode="json"),
            receiver_id=supplier.agent_id
        )
        return await self.send_message(supplier.endpoint, message)
    
    async def _request_logistics_quote(
        self,
        logistics: AgentFacts,
        origin: str,
        destination: str,
        cargo_details: Dict
    ) -> Optional[Dict]:
        request = LogisticsRequest(
            origin=origin,
            destination=destination,
            cargo_details=cargo_details,
            pickup_date=datetime.utcnow() + timedelta(days=7)
        )
        message = self.create_message(
            intent=IntentType.LOGISTICS_REQUEST,
            payload=request.model_dump(mode="json"),
            receiver_id=logistics.agent_id
        )
        return await self.send_message(logistics.endpoint, message)
    
    async def _negotiate_price(
        self,
        supplier: AgentFacts,
        original_price: float,
        proposed_price: float
    ) -> Optional[Dict]:
        message = self.create_message(
            intent=IntentType.NEGOTIATE,
            payload={
                "original_price": original_price,
                "proposed_price": proposed_price
            },
            receiver_id=supplier.agent_id
        )
        return await self.send_message(supplier.endpoint, message)
    
    async def _initiate_procurement(self, message: Message) -> Dict[str, Any]:
        product = message.payload.get("product", "ferrari_488")
        quantity = message.payload.get("quantity", 1)
        destination = message.payload.get("destination", "EU")
        
        report = await self.execute_one_click_purchase(product, quantity, destination)
        return {"status": "procurement_planned", "report": report.model_dump(mode="json")}
    
    async def _process_quote(self, message: Message) -> Dict[str, Any]:
        return {"status": "quote_received", "quote": message.payload}
    
    async def _assess_risks_with_ai(self, procurement: Dict) -> Dict[str, Any]:
        """AI-powered risk assessment."""
        risk_response = await self.llm.assess_supply_chain_risk({
            "quotes": procurement.get("quotes", []),
            "suppliers_count": len(procurement.get("quotes", [])),
            "discovery_paths": procurement.get("discovery_paths", []),
            "product": procurement.get("product"),
            "quantity": procurement.get("quantity")
        })
        
        if risk_response.success and risk_response.structured_output:
            return risk_response.structured_output
        
        return self._assess_risks(procurement)
    
    def _assess_risks(self, procurement: Dict) -> Dict[str, Any]:
        """Rule-based risk assessment (fallback)."""
        risks = []
        
        if len(procurement.get("quotes", [])) < 2:
            risks.append({
                "type": "supplier_concentration",
                "severity": "medium",
                "description": "Limited supplier options",
                "mitigation": "Identify and qualify alternative suppliers"
            })
        
        quotes = procurement.get("quotes", [])
        if quotes:
            max_lead = max(q.get("lead_time_days", 0) for q in quotes)
            if max_lead > 21:
                risks.append({
                    "type": "lead_time",
                    "severity": "medium",
                    "description": f"Long lead time: {max_lead} days",
                    "mitigation": "Consider expedited shipping or buffer inventory"
                })
            
            prices = [q.get("total_price", 0) for q in quotes]
            if prices and max(prices) > min(prices) * 1.5:
                risks.append({
                    "type": "price_volatility",
                    "severity": "low",
                    "description": "High price variance among suppliers",
                    "mitigation": "Lock in pricing with long-term contracts"
                })
        
        return {
            "risk_count": len(risks),
            "risks": risks,
            "overall_risk_level": "high" if len(risks) > 2 else "medium" if risks else "low",
            "ai_enhanced": False
        }
    
    def _create_error_report(self, procurement_id: str, error: str) -> CoordinationReport:
        return CoordinationReport(
            intent=f"Failed: {error}",
            discovery_paths=[],
            agents_involved=[],
            message_exchanges=[{"event": "error", "error": error}],
            negotiations=[],
            final_execution_plan={"error": error},
            total_cost=0,
            estimated_timeline_days=0,
            risk_assessment={"error": error}
        )
    
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered reasoning about procurement decisions."""
        reasoning_result = await self.llm_reason(
            ReasoningType.SUPPLIER_SELECTION,
            {
                "agent": self.facts.name,
                "active_procurements": self.active_procurements,
                "context": context
            },
            "Analyze the current procurement state and suggest optimal next actions."
        )
        
        return {
            "agent": self.facts.name,
            "status": "ready",
            "active_procurements": len(self.active_procurements),
            "ai_analysis": reasoning_result.get("content", ""),
            "ai_confidence": reasoning_result.get("confidence", 0),
            "llm_available": self.llm.is_available
        }
    
    def create_app(self) -> FastAPI:
        app = FastAPI(title=f"Procurement Agent: {self.facts.name}")
        
        @app.get("/")
        async def root():
            return {"agent": self.facts.name, "role": "procurement", "status": "operational"}
        
        @app.post("/message")
        async def receive_message(message: dict):
            msg = Message(**message)
            return await self.handle_message(msg)
        
        @app.post("/purchase")
        async def one_click_purchase(request: dict):
            report = await self.execute_one_click_purchase(
                product=request.get("product", "ferrari_488"),
                quantity=request.get("quantity", 1),
                destination=request.get("destination", "EU")
            )
            return report.model_dump(mode="json")
        
        @app.get("/procurements")
        async def get_procurements():
            return self.active_procurements
        
        @app.get("/reports")
        async def get_reports():
            return [r.model_dump(mode="json") for r in self.coordination_reports]
        
        return app


def create_procurement_agent() -> ProcurementAgent:
    return ProcurementAgent(
        name="AutoProcure AI",
        port=8001,
        region="GLOBAL"
    )
