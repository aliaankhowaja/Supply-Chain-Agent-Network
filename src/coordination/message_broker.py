from typing import Dict, Any, List, Callable, Optional
from datetime import datetime
from dataclasses import dataclass, field
import asyncio
from collections import defaultdict
import json

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.coordination.schemas import Message, MessageType, IntentType


@dataclass
class Subscription:
    agent_id: str
    intent_filter: Optional[List[IntentType]] = None
    callback: Optional[Callable] = None


class MessageBroker:
    def __init__(self):
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.subscriptions: Dict[str, List[Subscription]] = defaultdict(list)
        self.message_history: List[Message] = []
        self.running = False
    
    def subscribe(
        self,
        agent_id: str,
        topics: List[str],
        intent_filter: Optional[List[IntentType]] = None,
        callback: Optional[Callable] = None
    ):
        """Subscribe an agent to message topics"""
        sub = Subscription(
            agent_id=agent_id,
            intent_filter=intent_filter,
            callback=callback
        )
        for topic in topics:
            self.subscriptions[topic].append(sub)
    
    def unsubscribe(self, agent_id: str, topics: Optional[List[str]] = None):
        """Unsubscribe an agent from topics"""
        if topics is None:
            topics = list(self.subscriptions.keys())
        
        for topic in topics:
            self.subscriptions[topic] = [
                s for s in self.subscriptions[topic]
                if s.agent_id != agent_id
            ]
    
    async def publish(self, topic: str, message: Message):
        """Publish a message to a topic"""
        self.message_history.append(message)
        await self.message_queue.put((topic, message))
    
    async def broadcast(self, message: Message):
        """Broadcast message to all subscribers"""
        for topic in self.subscriptions:
            await self.publish(topic, message)
    
    async def start(self):
        """Start the message broker"""
        self.running = True
        while self.running:
            try:
                topic, message = await asyncio.wait_for(
                    self.message_queue.get(),
                    timeout=1.0
                )
                await self._dispatch(topic, message)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Broker error: {e}")
    
    async def _dispatch(self, topic: str, message: Message):
        """Dispatch message to subscribers"""
        subscribers = self.subscriptions.get(topic, [])
        
        for sub in subscribers:
            if sub.intent_filter:
                if message.intent not in sub.intent_filter:
                    continue
            
            if sub.callback:
                try:
                    await sub.callback(message)
                except Exception as e:
                    print(f"Callback error for {sub.agent_id}: {e}")
    
    def stop(self):
        """Stop the message broker"""
        self.running = False
    
    def get_history(self, limit: int = 100) -> List[Dict]:
        """Get message history"""
        return [
            {
                "message_id": m.message_id,
                "sender": m.sender_id,
                "receiver": m.receiver_id,
                "intent": m.intent.value,
                "timestamp": m.timestamp.isoformat()
            }
            for m in self.message_history[-limit:]
        ]


class CoordinationProtocol:
    """
    Defines the A2A-style coordination protocol for agent communication
    """
    
    @staticmethod
    def create_discovery_request(sender_id: str, criteria: Dict[str, Any]) -> Message:
        return Message(
            message_type=MessageType.REQUEST,
            intent=IntentType.DISCOVER,
            sender_id=sender_id,
            payload={"criteria": criteria}
        )
    
    @staticmethod
    def create_quote_request(
        sender_id: str,
        receiver_id: str,
        components: List[Dict],
        quantity: int
    ) -> Message:
        return Message(
            message_type=MessageType.REQUEST,
            intent=IntentType.QUOTE_REQUEST,
            sender_id=sender_id,
            receiver_id=receiver_id,
            payload={
                "components": components,
                "quantity": quantity,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def create_negotiation(
        sender_id: str,
        receiver_id: str,
        original_price: float,
        proposed_price: float,
        correlation_id: str
    ) -> Message:
        return Message(
            message_type=MessageType.NEGOTIATION,
            intent=IntentType.NEGOTIATE,
            sender_id=sender_id,
            receiver_id=receiver_id,
            correlation_id=correlation_id,
            payload={
                "original_price": original_price,
                "proposed_price": proposed_price
            }
        )
    
    @staticmethod
    def create_order(
        sender_id: str,
        receiver_id: str,
        order_details: Dict[str, Any],
        correlation_id: str
    ) -> Message:
        return Message(
            message_type=MessageType.REQUEST,
            intent=IntentType.ORDER,
            sender_id=sender_id,
            receiver_id=receiver_id,
            correlation_id=correlation_id,
            payload=order_details
        )
    
    @staticmethod
    def create_confirmation(
        sender_id: str,
        receiver_id: str,
        order_id: str,
        details: Dict[str, Any],
        correlation_id: str
    ) -> Message:
        return Message(
            message_type=MessageType.CONFIRMATION,
            intent=IntentType.ORDER_CONFIRMATION,
            sender_id=sender_id,
            receiver_id=receiver_id,
            correlation_id=correlation_id,
            payload={
                "order_id": order_id,
                "status": "confirmed",
                "details": details
            }
        )
    
    @staticmethod
    def validate_message(message: Message) -> bool:
        """Validate message structure"""
        if not message.sender_id:
            return False
        if not message.intent:
            return False
        if message.payload is None:
            return False
        return True


def create_message_schema_doc() -> str:
    """Generate MCP-style schema documentation"""
    return """
# Agent-to-Agent (A2A) Message Schema

## Message Structure
```json
{
    "message_id": "uuid",
    "correlation_id": "uuid (optional)",
    "message_type": "request|response|event|negotiation|confirmation|error",
    "intent": "discover|quote_request|quote_response|order|...",
    "sender_id": "agent-uuid",
    "receiver_id": "agent-uuid (optional)",
    "payload": {},
    "timestamp": "ISO8601",
    "trace": ["agent1:timestamp", "agent2:timestamp"]
}
```

## Intent Types
- `discover`: Agent discovery requests
- `quote_request`: Request for pricing quote
- `quote_response`: Response with pricing details
- `order`: Place an order
- `order_confirmation`: Confirm order receipt
- `logistics_request`: Request shipping quote
- `logistics_quote`: Shipping quote response
- `shipment_update`: Tracking updates
- `negotiate`: Price negotiation
- `accept`: Accept proposal
- `reject`: Reject proposal

## Protocol Flow
1. Discovery: Agent queries registry for partners
2. Quote: Buyer requests quotes from suppliers
3. Negotiation: Optional price negotiation rounds
4. Order: Buyer places order with selected supplier
5. Confirmation: Supplier confirms order
6. Logistics: Coordinate shipping
7. Tracking: Monitor execution
"""
