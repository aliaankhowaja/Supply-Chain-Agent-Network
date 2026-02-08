import asyncio
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from datetime import datetime
import random

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.config import REGISTRY_URL

console = Console()


class DisruptionSimulator:
    def __init__(self):
        self.disruptions = []
        self.recovery_actions = []
    
    async def inject_supplier_shortage(self, supplier_endpoint: str, component: str):
        """Simulate inventory shortage at a supplier"""
        console.print(f"\n[bold red]⚠️ DISRUPTION: Inventory shortage at supplier[/bold red]")
        console.print(f"  Component: {component}")
        console.print(f"  Endpoint: {supplier_endpoint}")
        
        self.disruptions.append({
            "type": "inventory_shortage",
            "component": component,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return await self._trigger_renegotiation(component)
    
    async def inject_logistics_delay(self, route: str, delay_days: int):
        """Simulate logistics delay (e.g., port closure)"""
        console.print(f"\n[bold red]⚠️ DISRUPTION: Logistics delay on route {route}[/bold red]")
        console.print(f"  Additional delay: {delay_days} days")
        
        self.disruptions.append({
            "type": "logistics_delay",
            "route": route,
            "delay_days": delay_days,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return await self._find_alternative_route(route)
    
    async def inject_price_shock(self, component: str, price_increase_pct: float):
        """Simulate price shock for a component"""
        console.print(f"\n[bold red]⚠️ DISRUPTION: Price shock for {component}[/bold red]")
        console.print(f"  Price increase: {price_increase_pct:.0%}")
        
        self.disruptions.append({
            "type": "price_shock",
            "component": component,
            "increase_pct": price_increase_pct,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return await self._negotiate_new_price(component, price_increase_pct)
    
    async def _trigger_renegotiation(self, component: str) -> dict:
        """Find alternative suppliers for the component"""
        console.print("\n[cyan]🔄 Autonomous Recovery: Searching for alternative suppliers...[/cyan]")
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{REGISTRY_URL}/discover/role/supplier")
                suppliers = response.json()
                
                alternative_suppliers = []
                for s in suppliers:
                    caps = s.get("capabilities", [])
                    if any(component.lower() in c.lower() for c in caps):
                        alternative_suppliers.append(s)
                
                if alternative_suppliers:
                    selected = alternative_suppliers[0]
                    recovery = {
                        "action": "switch_supplier",
                        "component": component,
                        "new_supplier": selected["name"],
                        "status": "success"
                    }
                    console.print(f"[green]✓ Found alternative: {selected['name']}[/green]")
                else:
                    recovery = {
                        "action": "switch_supplier",
                        "component": component,
                        "status": "failed",
                        "reason": "no_alternatives_found"
                    }
                    console.print("[yellow]! No alternatives found, escalating...[/yellow]")
                
                self.recovery_actions.append(recovery)
                return recovery
        
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    async def _find_alternative_route(self, original_route: str) -> dict:
        """Find alternative logistics route"""
        console.print("\n[cyan]🔄 Autonomous Recovery: Finding alternative route...[/cyan]")
        
        alternative_routes = {
            "EU-NA": ["EU-APAC-NA", "EU-SA-NA"],
            "APAC-EU": ["APAC-NA-EU", "APAC-ME-EU"],
            "NA-EU": ["NA-SA-EU", "NA-APAC-EU"]
        }
        
        alternatives = alternative_routes.get(original_route, [])
        
        if alternatives:
            selected = random.choice(alternatives)
            recovery = {
                "action": "reroute",
                "original_route": original_route,
                "new_route": selected,
                "additional_days": random.randint(2, 5),
                "additional_cost": random.randint(500, 2000),
                "status": "success"
            }
            console.print(f"[green]✓ Alternative route: {selected}[/green]")
            console.print(f"  Additional days: {recovery['additional_days']}")
            console.print(f"  Additional cost: ${recovery['additional_cost']}")
        else:
            recovery = {
                "action": "reroute",
                "original_route": original_route,
                "status": "failed",
                "reason": "no_alternatives"
            }
            console.print("[yellow]! No alternative routes available[/yellow]")
        
        self.recovery_actions.append(recovery)
        return recovery
    
    async def _negotiate_new_price(self, component: str, increase_pct: float) -> dict:
        """Negotiate with suppliers on price shock"""
        console.print("\n[cyan]🔄 Autonomous Recovery: Negotiating prices...[/cyan]")
        
        negotiation_rounds = random.randint(1, 3)
        final_increase = increase_pct
        
        for i in range(negotiation_rounds):
            counter_offer = final_increase * 0.7
            acceptance_threshold = increase_pct * 0.5
            
            if counter_offer <= acceptance_threshold:
                final_increase = counter_offer
                break
            else:
                final_increase = (final_increase + counter_offer) / 2
        
        recovery = {
            "action": "price_negotiation",
            "component": component,
            "original_increase": increase_pct,
            "negotiated_increase": final_increase,
            "savings_pct": (increase_pct - final_increase) / increase_pct,
            "rounds": negotiation_rounds,
            "status": "success"
        }
        
        console.print(f"[green]✓ Negotiated increase: {final_increase:.0%} (saved {recovery['savings_pct']:.0%})[/green]")
        
        self.recovery_actions.append(recovery)
        return recovery
    
    def generate_report(self) -> dict:
        """Generate disruption and recovery report"""
        return {
            "total_disruptions": len(self.disruptions),
            "total_recoveries": len(self.recovery_actions),
            "successful_recoveries": sum(1 for r in self.recovery_actions if r.get("status") == "success"),
            "disruptions": self.disruptions,
            "recovery_actions": self.recovery_actions,
            "resilience_score": sum(1 for r in self.recovery_actions if r.get("status") == "success") / max(len(self.disruptions), 1)
        }


async def run_disruption_demo():
    """Run the disruption simulation demo"""
    console.print(Panel.fit(
        "[bold yellow]🌪️ DISRUPTION SIMULATION DEMO[/bold yellow]\n\n"
        "This demo shows how agents autonomously handle:\n"
        "• Supplier inventory shortages\n"
        "• Logistics delays (port closures)\n"
        "• Price shocks\n\n"
        "All recovery is decentralized - no central orchestrator!",
        border_style="yellow"
    ))
    
    simulator = DisruptionSimulator()
    
    console.print("\n[bold]Checking registry status...[/bold]")
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            health = await client.get(f"{REGISTRY_URL}/health")
            data = health.json()
            console.print(f"[green]✓ Registry online: {data['total_agents']} agents[/green]")
    except:
        console.print("[yellow]Registry offline - running in simulation mode[/yellow]")
    
    console.print("\n" + "="*60)
    console.print("[bold]SCENARIO 1: Supplier Inventory Shortage[/bold]")
    console.print("="*60)
    await simulator.inject_supplier_shortage(
        "http://localhost:8002",
        "turbocharger"
    )
    await asyncio.sleep(1)
    
    console.print("\n" + "="*60)
    console.print("[bold]SCENARIO 2: Port Closure / Logistics Delay[/bold]")
    console.print("="*60)
    await simulator.inject_logistics_delay("EU-NA", 14)
    await asyncio.sleep(1)
    
    console.print("\n" + "="*60)
    console.print("[bold]SCENARIO 3: Component Price Shock[/bold]")
    console.print("="*60)
    await simulator.inject_price_shock("carbon_fiber_body", 0.35)
    await asyncio.sleep(1)
    
    report = simulator.generate_report()
    
    console.print("\n" + "="*60)
    console.print("[bold green]RESILIENCE REPORT[/bold green]")
    console.print("="*60)
    
    table = Table(title="Disruption Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Total Disruptions", str(report["total_disruptions"]))
    table.add_row("Recovery Actions", str(report["total_recoveries"]))
    table.add_row("Successful Recoveries", str(report["successful_recoveries"]))
    table.add_row("Resilience Score", f"{report['resilience_score']:.0%}")
    
    console.print(table)
    
    console.print(Panel.fit(
        f"[bold green]Decentralized Resilience Demonstrated![/bold green]\n\n"
        f"The agent network handled {report['total_disruptions']} disruptions\n"
        f"with {report['successful_recoveries']} successful recoveries.\n\n"
        f"All coordination was autonomous - no central orchestrator required.",
        border_style="green"
    ))


def main():
    asyncio.run(run_disruption_demo())


if __name__ == "__main__":
    main()
