from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
import uuid


class AgentRole(str, Enum):
    PROCUREMENT = "procurement"
    SUPPLIER = "supplier"
    LOGISTICS = "logistics"
    MANUFACTURER = "manufacturer"
    RETAILER = "retailer"


class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    NEGOTIATION = "negotiation"
    CONFIRMATION = "confirmation"
    ERROR = "error"


class IntentType(str, Enum):
    DISCOVER = "discover"
    QUOTE_REQUEST = "quote_request"
    QUOTE_RESPONSE = "quote_response"
    ORDER = "order"
    ORDER_CONFIRMATION = "order_confirmation"
    LOGISTICS_REQUEST = "logistics_request"
    LOGISTICS_QUOTE = "logistics_quote"
    SHIPMENT_UPDATE = "shipment_update"
    NEGOTIATE = "negotiate"
    ACCEPT = "accept"
    REJECT = "reject"


class AgentFacts(BaseModel):
    agent_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    role: AgentRole
    capabilities: List[str]
    endpoint: str
    region: str
    compliance: List[str] = []
    certifications: List[str] = []
    reputation_score: float = Field(default=1.0, ge=0.0, le=1.0)
    metadata: Dict[str, Any] = {}
    registered_at: datetime = Field(default_factory=datetime.utcnow)
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow)


class Message(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: Optional[str] = None
    message_type: MessageType
    intent: IntentType
    sender_id: str
    receiver_id: Optional[str] = None
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    trace: List[str] = []


class DiscoveryQuery(BaseModel):
    role: Optional[AgentRole] = None
    capabilities: List[str] = []
    region: Optional[str] = None
    compliance: List[str] = []
    min_reputation: float = 0.0


class QuoteRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    components: List[Dict[str, Any]]
    quantity: int
    delivery_deadline: Optional[datetime] = None
    destination: str
    requirements: Dict[str, Any] = {}


class QuoteResponse(BaseModel):
    request_id: str
    supplier_id: str
    components: List[Dict[str, Any]]
    unit_price: float
    total_price: float
    lead_time_days: int
    valid_until: datetime
    terms: Dict[str, Any] = {}


class Order(BaseModel):
    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    quote_id: str
    buyer_id: str
    seller_id: str
    components: List[Dict[str, Any]]
    quantity: int
    total_price: float
    delivery_address: str
    delivery_deadline: Optional[datetime] = None
    status: str = "pending"


class LogisticsRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    origin: str
    destination: str
    cargo_details: Dict[str, Any]
    pickup_date: datetime
    delivery_deadline: Optional[datetime] = None
    special_requirements: List[str] = []


class LogisticsQuote(BaseModel):
    request_id: str
    provider_id: str
    route: List[str]
    estimated_days: int
    cost: float
    carrier: str
    tracking_available: bool = True


class CoordinationReport(BaseModel):
    report_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    intent: str
    discovery_paths: List[Dict[str, Any]]
    agents_involved: List[str]
    message_exchanges: List[Dict[str, Any]]
    negotiations: List[Dict[str, Any]]
    final_execution_plan: Dict[str, Any]
    total_cost: float
    estimated_timeline_days: int
    risk_assessment: Dict[str, Any]
    generated_at: datetime = Field(default_factory=datetime.utcnow)
