from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    session_id: Optional[str] = None
    text: str
    
class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    reply: str
    source: str
    lang: str
    confidence: float
    session_id: str

class FAQItem(BaseModel):
    """FAQ item model"""
    id: int
    intent: str
    question: str
    answer_en: str
    answer_hi: Optional[str] = None
    answer_gu: Optional[str] = None
    answer_mr: Optional[str] = None
    answer_mw: Optional[str] = None
    answer_pa: Optional[str] = None
    source: str
    tags: Optional[List[str]] = []

class MessageLog(BaseModel):
    """Message log model"""
    id: Optional[int] = None
    session_id: str
    user_text: str
    detected_lang: str
    reply_text: str
    source: str
    confidence: float
    timestamp: Optional[datetime] = None

class AdminSummary(BaseModel):
    """Admin dashboard summary model"""
    total_queries: int
    total_sessions: int
    unresolved_count: int
    avg_confidence: float
    language_distribution: Dict[str, int]
    intent_distribution: Dict[str, int]
    recent_activity: List[Dict[str, Any]]

class SessionContext(BaseModel):
    """Session context model"""
    session_id: str
    last_intent: Optional[str] = None
    last_citation: Optional[str] = None
    slots: Dict[str, Any] = {}
    history: List[Dict[str, str]] = []