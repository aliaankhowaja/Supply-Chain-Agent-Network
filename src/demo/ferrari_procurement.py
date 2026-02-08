import asyncio
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime
import json

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.coordination.schemas import CoordinationReport

console = Console()


async def run_ferrari_demo():
    console.print(Panel.fit(
        "[bold red]🏎️  ONE CLICK AI DEMO[/bold red]\n"
        "[bold]Buy All Parts for a Ferrari in One Click[/bold]\n\n"
        "This demo shows autonomous multi-agent coordination:\n"
        "• Agent discovery via registry\n"
        "• Multi-supplier quote collection\n"
        "• Automated price negotiation\n"
        "• Logistics coordination\n"
        "• Complete execution plan generation",
        border_style="red"
    ))
    
    console.print("\n[bold cyan]Checking services...[/bold cyan]")
    
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            registry_health = await client.get("http://localhost:8000/health")
            console.print(f"  [green]✓[/green] Registry: {registry_health.json()['total_agents']} agents")
        except:
            console.print("[red]Registry not running! Start with: python -m src.launcher[/red]")
            return
        
        try:
            procurement = await client.get("http://localhost:8001/")
            console.print(f"  [green]✓[/green] Procurement Agent: operational")
        except:
            console.print("[red]Procurement agent not running![/red]")
            return
    
    console.print("\n" + "="*60)
    console.print("[bold yellow]INITIATING ONE-CLICK PURCHASE[/bold yellow]")
    console.print("Product: Ferrari 488 GTB")
    console.print("Quantity: 1")
    console.print("Destination: EU")
    console.print("="*60 + "\n")
    
    async with httpx.AsyncClient(timeout=60) as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Executing procurement cascade...", total=None)
            
            try:
                response = await client.post(
                    "http://localhost:8001/purchase",
                    json={
                        "product": "ferrari_488",
                        "quantity": 1,
                        "destination": "EU"
                    }
                )
                result = response.json()
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                return
        
        console.print("\n" + "="*60)
        console.print("[bold green]PROCUREMENT COMPLETE[/bold green]")
        console.print("="*60 + "\n")
        
        summary_table = Table(title="Execution Summary")
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")
        
        summary_table.add_row("Total Cost", f"${result.get('total_cost', 0):,.2f}")
        summary_table.add_row("Timeline", f"{result.get('estimated_timeline_days', 0)} days")
        
        risk = result.get("risk_assessment", {})
        risk_level = risk.get("overall_risk_level", "unknown")
        risk_emoji = "🔴" if risk_level == "high" else "🟡" if risk_level == "medium" else "🟢"
        summary_table.add_row("Risk Level", f"{risk_emoji} {risk_level.upper()}")
        
        agents = result.get("agents_involved", [])
        summary_table.add_row("Agents Involved", str(len(agents)))
        
        console.print(summary_table)
        
        console.print("\n[bold]Agents Coordinated:[/bold]")
        for agent in agents:
            console.print(f"  • {agent}")
        
        discovery = result.get("discovery_paths", [])
        if discovery:
            console.print("\n[bold]Discovery Paths:[/bold]")
            for path in discovery[:5]:
                console.print(f"  → {path.get('step', '')}: {path.get('found', '')}")
        
        negotiations = result.get("negotiations", [])
        if negotiations:
            console.print("\n[bold]Negotiations:[/bold]")
            for neg in negotiations:
                status = neg.get("result", {}).get("status", "unknown")
                emoji = "✓" if status == "accepted" else "↔"
                console.print(f"  {emoji} {neg.get('component', '')}: {status}")
        
        plan = result.get("final_execution_plan", {})
        if plan:
            console.print("\n[bold]Execution Plan:[/bold]")
            console.print(f"  Product: {plan.get('product', '')}")
            console.print(f"  Manufacturer: {plan.get('manufacturer', '')}")
            console.print(f"  Destination: {plan.get('delivery_destination', '')}")
            
            orders = plan.get("component_orders", [])
            if orders:
                console.print(f"\n  [bold]Component Orders ({len(orders)} items):[/bold]")
                for order in orders[:10]:
                    console.print(f"    • {order.get('component', '')}: {order.get('supplier', '')} @ ${order.get('price', 0):,.2f}")
                if len(orders) > 10:
                    console.print(f"    ... and {len(orders) - 10} more components")
        
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            f"[bold green]Order successfully planned![/bold green]\n\n"
            f"Total Investment: [bold]${result.get('total_cost', 0):,.2f}[/bold]\n"
            f"Delivery Timeline: [bold]{result.get('estimated_timeline_days', 0)} days[/bold]\n\n"
            f"All {len(agents)} agents coordinated autonomously.",
            title="🏎️ Ferrari Procurement Complete",
            border_style="green"
        ))
        
        console.print("\n[dim]Full report saved to coordination_report.json[/dim]")
        with open("coordination_report.json", "w") as f:
            json.dump(result, f, indent=2, default=str)


def main():
    asyncio.run(run_ferrari_demo())


if __name__ == "__main__":
    main()
