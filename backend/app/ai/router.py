import logging
import google.generativeai as genai
from app.config import get_settings
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
settings = get_settings()

class RouterOutput(BaseModel):
    decision: str = Field(description="One of: 'search', 'rag', 'chat'")
    reasoning: str = Field(description="Short explanation for the decision")

def route_query(query: str, has_documents: bool = False) -> str:
    """
    Decide whether to use Search, RAG (if docs exist), or simple Chat.
    Returns: 'search', 'rag', or 'chat'
    """
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(settings.gemini_model)
    
    # If no documents are selected/available, we can only do Search or Chat
    valid_options = "'search', 'chat'"
    if has_documents:
        valid_options = "'rag', 'search', 'chat'"
        
    prompt = f"""
    You are a query router. Analyze the user's input and decide the best tool to use.
    
    Valid Options: {valid_options}
    
    - 'rag': Use when the user asks about the content of the uploaded files, specific details within the documents, or explicitly refers to "this document/file".
    - 'search': Use for questions about public figures, real-time events, news, weather, or any external world knowledge that is unlikely to be in the user's private documents.
    - 'chat': Use for greetings, coding tasks, creative writing, or general conversational queries that don't need real-time data or document context.
    
    User Query: "{query}"
    
    Return ONLY a JSON with "decision" and "reasoning".
    """
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                response_schema=RouterOutput
            )
        )
        
        # Parse result
        import json
        result = json.loads(response.text)
        decision = result.get("decision", "chat").lower()
        
        # Fallback if invalid decision
        if decision == "rag" and not has_documents:
            return "chat"
            
        return decision
        
    except Exception as e:
        logger.error(f"Router failed: {e}")
        # Default safety fallback
        return "rag" if has_documents else "chat"
