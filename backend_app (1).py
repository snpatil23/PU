from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import pandas as pd
import numpy as np
import json
import uuid
from datetime import datetime
import logging
from pathlib import Path

from models import ChatRequest, ChatResponse, AdminSummary
from store import DatabaseManager
from rag import RAGEngine
from utils import detect_language, normalize_text, generate_session_id

# Initialize FastAPI app
app = FastAPI(title="Multilingual Campus Assistant", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Vite default ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
db_manager = DatabaseManager()
rag_engine = RAGEngine()

# Load initial FAQ data
DATA_DIR = Path(__file__).parent / "data"
FAQ_FILE = DATA_DIR / "faqs.csv"

# Session storage (in production, use Redis)
sessions: Dict[str, Dict[str, Any]] = {}

# Admin token validation
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "admin123")

def verify_admin_token(x_admin_token: str = Header(None)):
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return x_admin_token

@app.on_event("startup")
async def startup_event():
    """Initialize database and load FAQ data on startup"""
    try:
        await db_manager.initialize()
        
        # Load FAQ data if exists
        if FAQ_FILE.exists():
            await load_faqs()
            logging.info("FAQ data loaded successfully")
        else:
            logging.warning(f"FAQ file not found: {FAQ_FILE}")
            
    except Exception as e:
        logging.error(f"Startup error: {e}")

async def load_faqs():
    """Load FAQ data and rebuild RAG vectors"""
    try:
        df = pd.read_csv(FAQ_FILE)
        rag_engine.load_faqs(df)
        logging.info(f"Loaded {len(df)} FAQs")
    except Exception as e:
        logging.error(f"Error loading FAQs: {e}")
        raise

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint with multilingual support"""
    try:
        # Generate session ID if not provided
        if not request.session_id:
            request.session_id = generate_session_id()
        
        # Get or create session context
        session_context = sessions.get(request.session_id, {
            "last_intent": None,
            "last_citation": None,
            "slots": {},
            "history": []
        })
        
        # Detect language
        detected_lang = detect_language(request.text)
        
        # Normalize text for better matching
        normalized_text = normalize_text(request.text)
        
        # Get context-aware query
        context_query = normalized_text
        if session_context["last_intent"] and len(normalized_text.split()) <= 3:
            # Short query might be follow-up
            context_query = f"{session_context['last_intent']} {normalized_text}"
        
        # Retrieve answer using RAG
        result = rag_engine.retrieve(context_query, detected_lang)
        
        # Update session context
        session_context["last_intent"] = result.get("intent")
        session_context["last_citation"] = result["source"]
        session_context["history"].append({
            "user": request.text,
            "bot": result["reply"],
            "timestamp": datetime.now().isoformat()
        })
        sessions[request.session_id] = session_context
        
        # Log interaction
        await db_manager.log_message(
            session_id=request.session_id,
            user_text=request.text,
            detected_lang=detected_lang,
            reply_text=result["reply"],
            source=result["source"],
            confidence=result["confidence"]
        )
        
        return ChatResponse(
            reply=result["reply"],
            source=result["source"],
            lang=detected_lang,
            confidence=result["confidence"],
            session_id=request.session_id
        )
        
    except Exception as e:
        logging.error(f"Chat error: {e}")
        return ChatResponse(
            reply="I apologize, but I'm having trouble processing your request. Please contact the office for assistance.",
            source="System Error",
            lang="en",
            confidence=0.0,
            session_id=request.session_id or generate_session_id()
        )

@app.post("/admin/reindex")
async def reindex_faqs(admin_token: str = Depends(verify_admin_token)):
    """Reload FAQ data and rebuild vectors"""
    try:
        await load_faqs()
        return {"status": "success", "message": "FAQs reindexed successfully"}
    except Exception as e:
        logging.error(f"Reindex error: {e}")
        raise HTTPException(status_code=500, detail=f"Reindex failed: {str(e)}")

@app.post("/admin/upload_csv")
async def upload_csv(
    file: UploadFile = File(...),
    admin_token: str = Depends(verify_admin_token)
):
    """Upload new FAQ CSV and reindex"""
    try:
        # Validate file type
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="File must be a CSV")
        
        # Save uploaded file
        content = await file.read()
        FAQ_FILE.write_bytes(content)
        
        # Validate and reindex
        df = pd.read_csv(FAQ_FILE)
        required_columns = ['id', 'intent', 'question', 'answer_en', 'source']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required columns: {missing_columns}"
            )
        
        # Reindex
        rag_engine.load_faqs(df)
        
        return {
            "status": "success", 
            "message": f"Uploaded and indexed {len(df)} FAQs",
            "filename": file.filename
        }
        
    except Exception as e:
        logging.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/admin/logs")
async def get_logs(
    limit: int = 100,
    admin_token: str = Depends(verify_admin_token)
):
    """Get recent conversation logs"""
    try:
        logs = await db_manager.get_recent_logs(limit)
        return {"logs": logs}
    except Exception as e:
        logging.error(f"Get logs error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get logs: {str(e)}")

@app.get("/admin/summary", response_model=AdminSummary)
async def get_admin_summary(admin_token: str = Depends(verify_admin_token)):
    """Get admin dashboard summary"""
    try:
        summary = await db_manager.get_admin_summary()
        return summary
    except Exception as e:
        logging.error(f"Get summary error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")

@app.get("/admin/unresolved")
async def get_unresolved(
    limit: int = 50,
    admin_token: str = Depends(verify_admin_token)
):
    """Get unresolved queries (low confidence responses)"""
    try:
        unresolved = await db_manager.get_unresolved_queries(limit)
        return {"unresolved": unresolved}
    except Exception as e:
        logging.error(f"Get unresolved error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get unresolved: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)