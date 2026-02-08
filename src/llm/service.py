import json
import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
from rich.console import Console

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.config import GOOGLE_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_ENABLED

console = Console()


class ReasoningType(Enum):
    SUPPLIER_SELECTION = "supplier_selection"
    PRICE_NEGOTIATION = "price_negotiation"
    RISK_ASSESSMENT = "risk_assessment"
    LOGISTICS_OPTIMIZATION = "logistics_optimization"
    DEMAND_FORECAST = "demand_forecast"
    QUALITY_ANALYSIS = "quality_analysis"
    CONTRACT_ANALYSIS = "contract_analysis"


@dataclass
class LLMResponse:
    success: bool
    content: str
    reasoning: Optional[str] = None
    confidence: float = 0.0
    structured_output: Optional[Dict[str, Any]] = None
    tokens_used: int = 0


class LLMService:
    """Core LLM service for intelligent agent operations using Google Gemini."""
    
    def __init__(self, agent_name: str = "Agent", agent_role: str = "general"):
        self.agent_name = agent_name
        self.agent_role = agent_role
        self.client = None
        self._initialized = False
        
        if LLM_ENABLED and GOOGLE_API_KEY:
            try:
                from google import genai
                self._genai_client = genai.Client(api_key=GOOGLE_API_KEY)
                self.client = self._genai_client
                self._model_name = LLM_MODEL
                self._initialized = True
                console.print(f"[green]Gemini LLM initialized for {agent_name}[/green]")
            except Exception as e:
                console.print(f"[yellow]LLM init warning: {e}[/yellow]")
    
    @property
    def is_available(self) -> bool:
        return self._initialized and self.client is not None
    
    def _get_system_prompt(self, reasoning_type: ReasoningType) -> str:
        """Get specialized system prompt based on reasoning type."""
        base_prompt = f"""You are an intelligent AI agent named {self.agent_name} with role: {self.agent_role}.
You are part of a multi-agent supply chain coordination system for high-end automotive manufacturing.
Always provide clear, actionable insights. Be concise but thorough."""

        type_prompts = {
            ReasoningType.SUPPLIER_SELECTION: """
Focus on supplier evaluation considering:
- Price competitiveness and total cost of ownership
- Quality certifications and track record
- Lead time reliability and capacity
- Geographic proximity and logistics implications
- Risk factors (financial stability, geopolitical, single-source risk)
Provide a ranked recommendation with justification.""",

            ReasoningType.PRICE_NEGOTIATION: """
You are an expert negotiator. Consider:
- Market rates and competitive pricing
- Volume discounts and long-term contract benefits
- Quality-price tradeoffs
- Relationship value and future opportunities
Suggest negotiation tactics and target prices.""",

            ReasoningType.RISK_ASSESSMENT: """
Analyze supply chain risks including:
- Single-source dependency risks
- Geographic concentration risks
- Quality and compliance risks
- Financial/credit risks
- Lead time and capacity risks
- Market volatility risks
Provide risk scores and mitigation strategies.""",

            ReasoningType.LOGISTICS_OPTIMIZATION: """
Optimize logistics considering:
- Cost vs. speed tradeoffs
- Route efficiency and carrier reliability
- Customs and regulatory requirements
- Consolidation opportunities
- Environmental impact
Recommend optimal shipping strategies.""",

            ReasoningType.DEMAND_FORECAST: """
Analyze demand patterns considering:
- Historical trends and seasonality
- Market indicators and economic factors
- Customer behavior patterns
- Competitive landscape
Provide demand forecasts with confidence levels.""",

            ReasoningType.QUALITY_ANALYSIS: """
Evaluate quality factors including:
- Certification compliance (ISO, IATF)
- Defect rates and return history
- Testing and inspection protocols
- Continuous improvement indicators
Provide quality scores and recommendations.""",

            ReasoningType.CONTRACT_ANALYSIS: """
Review contract terms for:
- Pricing and payment terms
- Liability and warranty provisions
- Force majeure and termination clauses
- Service level agreements
- Risk allocation
Highlight key concerns and negotiation points."""
        }
        
        return base_prompt + type_prompts.get(reasoning_type, "")
    
    async def reason(
        self,
        reasoning_type: ReasoningType,
        context: Dict[str, Any],
        question: str,
        structured_output: bool = False
    ) -> LLMResponse:
        """Perform intelligent reasoning on a given context and question."""
        
        if not self.is_available:
            return self._fallback_reasoning(reasoning_type, context, question)
        
        try:
            system_prompt = self._get_system_prompt(reasoning_type)
            
            user_message = f"""Context:
{json.dumps(context, indent=2, default=str)}

Question/Task:
{question}

{"Provide your response as valid JSON with keys: 'decision', 'reasoning', 'confidence' (0-1), 'recommendations' (list)." if structured_output else "Provide a clear, actionable response."}"""

            full_prompt = f"{system_prompt}\n\n{user_message}"
            
            import asyncio
            from google.genai import types
            
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self._model_name,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    temperature=LLM_TEMPERATURE,
                )
            )
            
            content = response.text
            tokens = 0  # Gemini doesn't return token count the same way
            
            structured = None
            confidence = 0.8
            
            if structured_output:
                try:
                    json_start = content.find('{')
                    json_end = content.rfind('}') + 1
                    if json_start >= 0 and json_end > json_start:
                        structured = json.loads(content[json_start:json_end])
                        confidence = structured.get("confidence", 0.8)
                except:
                    pass
            
            console.print(f"[blue]🤖 {self.agent_name} Gemini reasoning complete[/blue]")
            
            return LLMResponse(
                success=True,
                content=content,
                reasoning=content,
                confidence=confidence,
                structured_output=structured,
                tokens_used=tokens
            )
            
        except Exception as e:
            console.print(f"[yellow]LLM reasoning error: {e}, using fallback[/yellow]")
            return self._fallback_reasoning(reasoning_type, context, question)
    
    def _fallback_reasoning(
        self,
        reasoning_type: ReasoningType,
        context: Dict[str, Any],
        question: str
    ) -> LLMResponse:
        """Rule-based fallback when LLM is unavailable."""
        
        if reasoning_type == ReasoningType.SUPPLIER_SELECTION:
            quotes = context.get("quotes", [])
            if quotes:
                best = min(quotes, key=lambda q: q.get("total_price", float('inf')))
                return LLMResponse(
                    success=True,
                    content=f"Selected supplier with lowest price: ${best.get('total_price', 0):.2f}",
                    reasoning="Rule-based: lowest price selection",
                    confidence=0.6,
                    structured_output={
                        "decision": "select_lowest_price",
                        "selected": best,
                        "reasoning": "Fallback rule: minimum cost selection"
                    }
                )
        
        elif reasoning_type == ReasoningType.PRICE_NEGOTIATION:
            current_price = context.get("current_price", 0)
            market_avg = context.get("market_average", current_price)
            target = min(current_price, market_avg * 0.95)  # 5% below market
            return LLMResponse(
                success=True,
                content=f"Target negotiation price: ${target:.2f}",
                reasoning="Rule-based: 5% below market average",
                confidence=0.5,
                structured_output={
                    "decision": "negotiate_down",
                    "target_price": target,
                    "max_discount": "10%"
                }
            )
        
        elif reasoning_type == ReasoningType.RISK_ASSESSMENT:
            suppliers = context.get("suppliers", [])
            single_source = len(suppliers) == 1
            risk_score = 0.8 if single_source else 0.4
            return LLMResponse(
                success=True,
                content=f"Risk score: {risk_score:.1f}/1.0",
                reasoning="Rule-based: single-source risk assessment",
                confidence=0.5,
                structured_output={
                    "risk_score": risk_score,
                    "single_source_risk": single_source,
                    "mitigation": "Diversify supplier base" if single_source else "Monitor supplier performance"
                }
            )
        
        elif reasoning_type == ReasoningType.LOGISTICS_OPTIMIZATION:
            options = context.get("logistics_options", [])
            if options:
                best = min(options, key=lambda o: o.get("cost", 0) + o.get("days", 0) * 100)
                return LLMResponse(
                    success=True,
                    content=f"Optimal route: {best.get('carrier', 'Unknown')}",
                    reasoning="Rule-based: cost-speed balanced selection",
                    confidence=0.6,
                    structured_output={"selected_option": best}
                )
        
        return LLMResponse(
            success=True,
            content="Proceeding with default decision rules.",
            reasoning="Rule-based fallback active",
            confidence=0.4,
            structured_output={"fallback": True}
        )
    
    async def generate_negotiation_response(
        self,
        offer: Dict[str, Any],
        constraints: Dict[str, Any],
        history: List[Dict[str, Any]] = None
    ) -> LLMResponse:
        """Generate an intelligent negotiation counter-offer."""
        
        context = {
            "current_offer": offer,
            "our_constraints": constraints,
            "negotiation_history": history or []
        }
        
        question = """Analyze this negotiation situation and generate a response.
Should we accept, counter-offer, or reject? If counter-offering, what terms should we propose?
Consider our constraints and the negotiation history."""
        
        return await self.reason(
            ReasoningType.PRICE_NEGOTIATION,
            context,
            question,
            structured_output=True
        )
    
    async def analyze_supplier_quotes(
        self,
        quotes: List[Dict[str, Any]],
        requirements: Dict[str, Any],
        preferences: Dict[str, Any] = None
    ) -> LLMResponse:
        """Analyze and rank supplier quotes intelligently."""
        
        context = {
            "quotes": quotes,
            "requirements": requirements,
            "preferences": preferences or {"priority": "cost_effective"}
        }
        
        question = """Analyze these supplier quotes and rank them.
Consider price, lead time, quality indicators, and risk factors.
Provide a ranked list with justification for each ranking."""
        
        return await self.reason(
            ReasoningType.SUPPLIER_SELECTION,
            context,
            question,
            structured_output=True
        )
    
    async def assess_supply_chain_risk(
        self,
        supply_chain_state: Dict[str, Any]
    ) -> LLMResponse:
        """Assess current supply chain risks."""
        
        question = """Analyze the current supply chain state and identify risks.
Provide risk scores for different categories and mitigation recommendations."""
        
        return await self.reason(
            ReasoningType.RISK_ASSESSMENT,
            supply_chain_state,
            question,
            structured_output=True
        )
    
    async def optimize_logistics(
        self,
        shipment_details: Dict[str, Any],
        available_options: List[Dict[str, Any]]
    ) -> LLMResponse:
        """Optimize logistics routing and carrier selection."""
        
        context = {
            "shipment": shipment_details,
            "logistics_options": available_options
        }
        
        question = """Analyze the available logistics options for this shipment.
Consider cost, speed, reliability, and special requirements.
Recommend the optimal option with justification."""
        
        return await self.reason(
            ReasoningType.LOGISTICS_OPTIMIZATION,
            context,
            question,
            structured_output=True
        )


class AgentIntelligence:
    """High-level intelligence interface for agents."""
    
    def __init__(self, agent_name: str, agent_role: str):
        self.llm = LLMService(agent_name, agent_role)
        self.decision_history: List[Dict[str, Any]] = []
    
    async def make_decision(
        self,
        decision_type: str,
        context: Dict[str, Any],
        options: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make an intelligent decision based on context and options."""
        
        reasoning_map = {
            "supplier_selection": ReasoningType.SUPPLIER_SELECTION,
            "negotiation": ReasoningType.PRICE_NEGOTIATION,
            "risk": ReasoningType.RISK_ASSESSMENT,
            "logistics": ReasoningType.LOGISTICS_OPTIMIZATION,
            "forecast": ReasoningType.DEMAND_FORECAST,
            "quality": ReasoningType.QUALITY_ANALYSIS
        }
        
        reasoning_type = reasoning_map.get(decision_type, ReasoningType.SUPPLIER_SELECTION)
        
        if options:
            context["available_options"] = options
        
        question = f"Make a decision for: {decision_type}. Analyze the context and recommend the best course of action."
        
        response = await self.llm.reason(reasoning_type, context, question, structured_output=True)
        
        decision = {
            "type": decision_type,
            "context_summary": str(context)[:200],
            "decision": response.structured_output or {"content": response.content},
            "confidence": response.confidence,
            "reasoning": response.reasoning,
            "llm_used": self.llm.is_available
        }
        
        self.decision_history.append(decision)
        
        return decision
    
    async def explain_decision(self, decision_id: int = -1) -> str:
        """Get a natural language explanation of a past decision."""
        
        if not self.decision_history:
            return "No decisions have been made yet."
        
        decision = self.decision_history[decision_id]
        
        if not self.llm.is_available:
            return f"Decision: {decision['type']}\nReasoning: {decision.get('reasoning', 'Rule-based decision')}"
        
        context = {"decision_record": decision}
        question = "Explain this decision in clear, business-friendly language. Highlight key factors and trade-offs."
        
        response = await self.llm.reason(
            ReasoningType.SUPPLIER_SELECTION,
            context,
            question
        )
        
        return response.content
    
    async def suggest_improvements(self, performance_data: Dict[str, Any]) -> List[str]:
        """Suggest improvements based on performance data."""
        
        if not self.llm.is_available:
            return ["Monitor supplier performance", "Review pricing periodically", "Diversify supplier base"]
        
        context = {
            "performance": performance_data,
            "decision_history": self.decision_history[-10:] if self.decision_history else []
        }
        
        question = """Based on the performance data and decision history, suggest 3-5 specific improvements
for supply chain operations. Focus on actionable recommendations."""
        
        response = await self.llm.reason(
            ReasoningType.RISK_ASSESSMENT,
            context,
            question,
            structured_output=True
        )
        
        if response.structured_output and "recommendations" in response.structured_output:
            return response.structured_output["recommendations"]
        
        lines = response.content.split('\n')
        suggestions = [line.strip('- ').strip() for line in lines if line.strip().startswith(('-', '•', '*', '1', '2', '3'))]
        return suggestions[:5] if suggestions else ["Review and optimize current processes"]
