import asyncio
import uvicorn
import multiprocessing
from rich.console import Console
from rich.panel import Panel

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")

console = Console()


def run_registry():
    from src.registry.server import app
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")


def run_agent(agent_module: str, agent_factory: str, port: int):
    import importlib
    module = importlib.import_module(agent_module)
    factory = getattr(module, agent_factory)
    agent = factory()
    
    async def startup():
        await agent.register()
    
    app = agent.create_app()
    
    @app.on_event("startup")
    async def on_startup():
        await startup()
    
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")


def main():
    console.print(Panel.fit(
        "[bold cyan]One Click AI - Supply Chain Agent Network[/bold cyan]\n"
        "Starting all services...",
        border_style="cyan"
    ))
    
    processes = []
    
    console.print("[yellow]Starting Registry Service on port 8000...[/yellow]")
    p_registry = multiprocessing.Process(target=run_registry)
    p_registry.start()
    processes.append(p_registry)
    
    import time
    time.sleep(2)
    
    agents = [
        ("src.agents.procurement", "create_procurement_agent", 8001),
        ("src.agents.supplier", "create_engine_supplier", 8002),
        ("src.agents.supplier", "create_electronics_supplier", 8003),
        ("src.agents.supplier", "create_chassis_supplier", 8004),
        ("src.agents.logistics", "create_logistics_agent", 8005),
        ("src.agents.manufacturer", "create_manufacturer_agent", 8006),
        ("src.agents.retailer", "create_retailer_agent", 8007),
    ]
    
    for module, factory, port in agents:
        console.print(f"[yellow]Starting {factory} on port {port}...[/yellow]")
        p = multiprocessing.Process(target=run_agent, args=(module, factory, port))
        p.start()
        processes.append(p)
        time.sleep(0.5)
    
    console.print("\n[bold green]All services started![/bold green]")
    console.print(Panel.fit(
        "Services running:\n"
        "  Registry:     http://localhost:8000\n"
        "  Procurement:  http://localhost:8001\n"
        "  Supplier 1:   http://localhost:8002\n"
        "  Supplier 2:   http://localhost:8003\n"
        "  Supplier 3:   http://localhost:8004\n"
        "  Logistics:    http://localhost:8005\n"
        "  Manufacturer: http://localhost:8006\n"
        "  Retailer:     http://localhost:8007\n\n"
        "[cyan]Dashboard: streamlit run src/visualization/dashboard.py[/cyan]\n"
        "[cyan]Demo: python -m src.demo.ferrari_procurement[/cyan]\n\n"
        "Press Ctrl+C to stop all services",
        border_style="green"
    ))
    
    try:
        for p in processes:
            p.join()
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down services...[/yellow]")
        for p in processes:
            p.terminate()
        console.print("[green]All services stopped.[/green]")


if __name__ == "__main__":
    main()
