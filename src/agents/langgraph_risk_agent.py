from typing import Dict, Any, List, TypedDict, Annotated
from datetime import datetime
import httpx
import operator
import asyncio
from rich.console import Console

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    print("LangGraph not available. Install with: pip install langgraph")

try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.config import REGISTRY_URL, GOOGLE_API_KEY, LLM_MODEL, LLM_ENABLED


console = Console()


class RiskState(TypedDict):
    supply_chain_data: Dict[str, Any]
    risk_factors: Annotated[List[Dict], operator.add]
    risk_score: float
    recommendations: List[str]
    analysis_complete: bool
    llm_analysis: str


def get_llm_client():
    """Get Gemini client if available."""
    if LLM_ENABLED and GEMINI_AVAILABLE and GOOGLE_API_KEY:
        return genai.Client(api_key=GOOGLE_API_KEY)
    return None


def fetch_supply_chain_state(state: RiskState) -> RiskState:
    """Fetch current state from the agent registry"""
    console.print("[cyan]LangGraph Agent:[/cyan] Fetching supply chain state...")
    
    try:
        with httpx.Client(timeout=10) as client:
            agents = client.get(f"{REGISTRY_URL}/agents").json()
            messages = client.get(f"{REGISTRY_URL}/messages").json()
            health = client.get(f"{REGISTRY_URL}/health").json()
            
            state["supply_chain_data"] = {
                "agents": agents,
                "message_count": len(messages),
                "health": health,
                "fetched_at": datetime.utcnow().isoformat()
            }
    except Exception as e:
        console.print(f"[red]Failed to fetch data: {e}[/red]")
        state["supply_chain_data"] = {"error": str(e)}
    
    return state


def analyze_supplier_concentration(state: RiskState) -> RiskState:
    """Analyze supplier concentration risk"""
    console.print("[cyan]LangGraph Agent:[/cyan] Analyzing supplier concentration...")
    
    data = state.get("supply_chain_data", {})
    agents = data.get("agents", [])
    
    suppliers = [a for a in agents if a.get("role") == "supplier"]
    
    if len(suppliers) < 2:
        state["risk_factors"] = [{
            "type": "supplier_concentration",
            "severity": "high",
            "score": 0.8,
            "description": "Critical: Less than 2 suppliers available"
        }]
    elif len(suppliers) < 4:
        state["risk_factors"] = [{
            "type": "supplier_concentration", 
            "severity": "medium",
            "score": 0.4,
            "description": "Limited supplier diversity"
        }]
    else:
        state["risk_factors"] = [{
            "type": "supplier_concentration",
            "severity": "low",
            "score": 0.1,
            "description": "Adequate supplier diversity"
        }]
    
    regions = {}
    for s in suppliers:
        r = s.get("region", "unknown")
        regions[r] = regions.get(r, 0) + 1
    
    if regions:
        max_concentration = max(regions.values()) / max(len(suppliers), 1)
        if max_concentration > 0.6:
            state["risk_factors"] = [{
                "type": "geographic_concentration",
                "severity": "high",
                "score": 0.7,
                "description": f"High geographic concentration: {max_concentration:.0%} in one region"
            }]
    
    return state


def analyze_communication_health(state: RiskState) -> RiskState:
    """Analyze agent communication health"""
    console.print("[cyan]LangGraph Agent:[/cyan] Analyzing communication health...")
    
    data = state.get("supply_chain_data", {})
    health = data.get("health", {})
    
    total = health.get("total_agents", 0)
    healthy = health.get("healthy_agents", 0)
    
    if total == 0:
        state["risk_factors"] = [{
            "type": "network_health",
            "severity": "critical",
            "score": 1.0,
            "description": "No agents online"
        }]
    elif healthy / max(total, 1) < 0.5:
        state["risk_factors"] = [{
            "type": "network_health",
            "severity": "high",
            "score": 0.7,
            "description": f"Only {healthy}/{total} agents healthy"
        }]
    else:
        state["risk_factors"] = [{
            "type": "network_health",
            "severity": "low",
            "score": 0.1,
            "description": f"Network healthy: {healthy}/{total} agents online"
        }]
    
    return state


def calculate_risk_score(state: RiskState) -> RiskState:
    """Calculate overall risk score"""
    console.print("[cyan]LangGraph Agent:[/cyan] Calculating overall risk score...")
    
    factors = state.get("risk_factors", [])
    
    if not factors:
        state["risk_score"] = 0.0
        return state
    
    weights = {
        "supplier_concentration": 0.35,
        "geographic_concentration": 0.25,
        "network_health": 0.4
    }
    
    total_weight = 0
    weighted_score = 0
    
    for factor in factors:
        factor_type = factor.get("type", "")
        weight = weights.get(factor_type, 0.2)
        weighted_score += factor.get("score", 0) * weight
        total_weight += weight
    
    state["risk_score"] = weighted_score / max(total_weight, 1)
    
    return state


def generate_recommendations(state: RiskState) -> RiskState:
    """Generate risk mitigation recommendations using LLM when available."""
    console.print("[cyan]LangGraph Agent:[/cyan] Generating AI-powered recommendations...")
    
    factors = state.get("risk_factors", [])
    score = state.get("risk_score", 0)
    
    client = get_llm_client()
    if client:
        try:
            risk_summary = "\n".join([
                f"- {f['type']}: {f['description']} (severity: {f['severity']}, score: {f['score']})"
                for f in factors
            ])
            
            prompt = f"""You are a supply chain risk analyst expert. Provide specific, actionable 
recommendations for mitigating supply chain risks. Focus on practical steps that can be implemented 
within 30-90 days. Be concise but thorough.

Analyze these supply chain risk factors and provide 3-5 specific recommendations:

Risk Factors:
{risk_summary}

Overall Risk Score: {score:.2f}/1.0

Provide actionable recommendations to mitigate these risks."""
            
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=500,
                )
            )
            
            ai_recommendations = response.text
            state["llm_analysis"] = ai_recommendations
            
            lines = ai_recommendations.split('\n')
            recommendations = []
            for line in lines:
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                    clean_line = line.lstrip('0123456789.-•) ').strip()
                    if clean_line and len(clean_line) > 10:
                        recommendations.append(clean_line)
            
            if recommendations:
                state["recommendations"] = recommendations[:5]
                console.print("[green]LLM-powered recommendations generated[/green]")
                state["analysis_complete"] = True
                return state
                
        except Exception as e:
            console.print(f"[yellow]LLM analysis failed: {e}, using rule-based[/yellow]")
    
    recommendations = []
    for factor in factors:
        severity = factor.get("severity", "")
        factor_type = factor.get("type", "")
        
        if factor_type == "supplier_concentration" and severity in ["high", "medium"]:
            recommendations.append("Onboard additional suppliers to reduce concentration risk")
        
        if factor_type == "geographic_concentration" and severity == "high":
            recommendations.append("Diversify supplier base across multiple regions")
            recommendations.append("Establish backup suppliers in different geographies")
        
        if factor_type == "network_health" and severity in ["high", "critical"]:
            recommendations.append("Investigate and restore offline agents")
            recommendations.append("Implement redundant agent instances")
    
    if score > 0.6:
        recommendations.append("Consider implementing real-time monitoring alerts")
        recommendations.append("Review and update business continuity plans")
    
    state["recommendations"] = recommendations or ["No immediate actions required"]
    state["llm_analysis"] = "Rule-based analysis (LLM unavailable)"
    state["analysis_complete"] = True
    
    return state


def should_continue(state: RiskState) -> str:
    """Determine next step in the graph"""
    if state.get("analysis_complete"):
        return END
    return "calculate_score"


def create_risk_assessment_graph():
    """Create the LangGraph workflow for risk assessment"""
    if not LANGGRAPH_AVAILABLE:
        return None
    
    workflow = StateGraph(RiskState)
    
    workflow.add_node("fetch_data", fetch_supply_chain_state)
    workflow.add_node("analyze_suppliers", analyze_supplier_concentration)
    workflow.add_node("analyze_health", analyze_communication_health)
    workflow.add_node("calculate_score", calculate_risk_score)
    workflow.add_node("generate_recommendations", generate_recommendations)
    
    workflow.set_entry_point("fetch_data")
    workflow.add_edge("fetch_data", "analyze_suppliers")
    workflow.add_edge("analyze_suppliers", "analyze_health")
    workflow.add_edge("analyze_health", "calculate_score")
    workflow.add_edge("calculate_score", "generate_recommendations")
    workflow.add_edge("generate_recommendations", END)
    
    return workflow.compile()


async def run_risk_assessment() -> Dict[str, Any]:
    """Run the LangGraph risk assessment agent"""
    console.print("\n[bold magenta]LangGraph Risk Assessment Agent[/bold magenta]")
    console.print("[dim]Demonstrating cross-framework interoperability[/dim]\n")
    
    graph = create_risk_assessment_graph()
    
    if not graph:
        return {"error": "LangGraph not available"}
    
    initial_state: RiskState = {
        "supply_chain_data": {},
        "risk_factors": [],
        "risk_score": 0.0,
        "recommendations": [],
        "analysis_complete": False,
        "llm_analysis": ""
    }
    
    result = graph.invoke(initial_state)
    
    console.print("\n[bold green]Risk Assessment Complete[/bold green]")
    console.print(f"Overall Risk Score: {result['risk_score']:.2f}")
    console.print(f"Risk Factors Identified: {len(result['risk_factors'])}")
    
    if result.get("llm_analysis") and result["llm_analysis"] != "Rule-based analysis (LLM unavailable)":
        console.print("\n[bold cyan]AI Analysis:[/bold cyan]")
        console.print(result["llm_analysis"][:500] + "..." if len(result.get("llm_analysis", "")) > 500 else result.get("llm_analysis", ""))
    
    console.print("\n[bold]Recommendations:[/bold]")
    for rec in result["recommendations"]:
        console.print(f"  • {rec}")
    
    return result


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_risk_assessment())
