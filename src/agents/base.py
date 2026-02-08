from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
import httpx
import asyncio
from datetime import datetime
from rich.console import Console

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.coordination.schemas import AgentFacts, Message, MessageType, IntentType, DiscoveryQuery
from src.config import REGISTRY_URL, DEFAULT_TIMEOUT
from src.llm.service import LLMService, AgentIntelligence, ReasoningType

console = Console()


class BaseAgent(ABC):
    def __init__(self, agent_facts: AgentFacts):
        self.facts = agent_facts
        self.registry_url = REGISTRY_URL
        self.message_history: List[Message] = []
        self.active_negotiations: Dict[str, Any] = {}
        self._client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)
        
        self.intelligence = AgentIntelligence(
            agent_name=agent_facts.name,
            agent_role=agent_facts.role.value
        )
        self.llm = self.intelligence.llm
    
    async def register(self):
        """Register with the agent registry"""
        try:
            response = await self._client.post(
                f"{self.registry_url}/register",
                json=self.facts.model_dump(mode="json")
            )
            if response.status_code == 200:
                console.print(f"[green]{self.facts.name} registered successfully[/green]")
                return True
        except Exception as e:
            console.print(f"[red]Registration failed for {self.facts.name}: {e}[/red]")
        return False
    
    async def heartbeat(self):
        """Send heartbeat to registry"""
        try:
            await self._client.post(f"{self.registry_url}/heartbeat/{self.facts.agent_id}")
        except:
            pass
    
    async def discover(self, query: DiscoveryQuery) -> List[AgentFacts]:
        """Discover other agents via registry"""
        try:
            response = await self._client.post(
                f"{self.registry_url}/discover",
                json=query.model_dump(mode="json")
            )
            if response.status_code == 200:
                return [AgentFacts(**a) for a in response.json()]
        except Exception as e:
            console.print(f"[red]Discovery failed: {e}[/red]")
        return []
    
    async def send_message(self, target_endpoint: str, message: Message) -> Optional[Dict]:
        """Send message to another agent"""
        message.trace.append(f"{self.facts.agent_id}:{datetime.utcnow().isoformat()}")
        self.message_history.append(message)
        
        await self._log_message(message)
        
        try:
            response = await self._client.post(
                f"{target_endpoint}/message",
                json=message.model_dump(mode="json")
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            console.print(f"[red]Message send failed: {e}[/red]")
        return None
    
    async def _log_message(self, message: Message):
        """Log message to registry for tracing"""
        try:
            await self._client.post(
                f"{self.registry_url}/log_message",
                json={
                    "message_id": message.message_id,
                    "sender_id": message.sender_id,
                    "receiver_id": message.receiver_id,
                    "intent": message.intent.value,
                    "type": message.message_type.value
                }
            )
        except:
            pass
    
    def create_message(
        self,
        intent: IntentType,
        payload: Dict[str, Any],
        receiver_id: Optional[str] = None,
        message_type: MessageType = MessageType.REQUEST,
        correlation_id: Optional[str] = None
    ) -> Message:
        """Create a new message"""
        return Message(
            message_type=message_type,
            intent=intent,
            sender_id=self.facts.agent_id,
            receiver_id=receiver_id,
            payload=payload,
            correlation_id=correlation_id
        )
    
    @abstractmethod
    async def handle_message(self, message: Message) -> Dict[str, Any]:
        """Process incoming message - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    async def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Agent reasoning/decision making - must be implemented by subclasses"""
        pass
    
    async def intelligent_decide(
        self,
        decision_type: str,
        context: Dict[str, Any],
        options: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        return await self.intelligence.make_decision(decision_type, context, options)
    
    async def llm_reason(
        self,
        reasoning_type: ReasoningType,
        context: Dict[str, Any],
        question: str
    ) -> Dict[str, Any]:
        """Direct LLM reasoning call."""
        response = await self.llm.reason(reasoning_type, context, question, structured_output=True)
        return {
            "success": response.success,
            "content": response.content,
            "confidence": response.confidence,
            "structured": response.structured_output
        }
    
    async def analyze_negotiation(
        self,
        offer: Dict[str, Any],
        constraints: Dict[str, Any],
        history: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        response = await self.llm.generate_negotiation_response(offer, constraints, history)
        return {
            "should_accept": response.structured_output.get("decision") == "accept" if response.structured_output else False,
            "counter_offer": response.structured_output.get("counter_offer") if response.structured_output else None,
            "reasoning": response.reasoning,
            "confidence": response.confidence
        }
    
    async def start_heartbeat_loop(self):
        """Background heartbeat task"""
        while True:
            await self.heartbeat()
            await asyncio.sleep(30)
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            await self._client.delete(f"{self.registry_url}/unregister/{self.facts.agent_id}")
        except:
            pass
        await self._client.aclose()
