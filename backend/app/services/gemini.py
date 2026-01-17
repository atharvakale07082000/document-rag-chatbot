"""
Gemini Chat Service
Streaming chat generation with Gemini.
"""
import logging
from typing import AsyncGenerator, List, Dict, Any, Optional
import google.generativeai as genai
from app.config import get_settings
from app.prompts import get_system_prompt, format_rag_prompt, get_no_context_response

logger = logging.getLogger(__name__)

# Initialize on first use
_model = None


def _get_model():
    """Get or create Gemini model."""
    global _model
    if _model is None:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        
        # Configure model with system prompt
        _model = genai.GenerativeModel(
            settings.gemini_model,
            system_instruction=get_system_prompt(),
            generation_config=genai.GenerationConfig(
                temperature=0.3,
                top_p=0.95,
                max_output_tokens=2048,
            )
        )
        logger.info("Gemini model initialized")
    return _model


async def generate_response_stream(
    question: str,
    context: str,
    chat_history: Optional[List[Dict[str, str]]] = None
) -> AsyncGenerator[str, None]:
    """
    Generate streaming response using Gemini.
    
    Args:
        question: User question
        context: Retrieved context from documents
        chat_history: Optional previous messages
        
    Yields:
        Response tokens
    """
    model = _get_model()
    
    # If no context, return canned response
    if not context or not context.strip():
        response = get_no_context_response()
        for word in response.split():
            yield word + " "
        return
    
    # Format prompt
    prompt = format_rag_prompt(context=context, question=question)
    
    try:
        # Build messages with history if provided
        messages = []
        if chat_history:
            for msg in chat_history[-4:]:  # Keep last 4 messages for context
                messages.append({
                    "role": msg["role"],
                    "parts": [msg["content"]]
                })
        
        # Add current question
        messages.append({
            "role": "user",
            "parts": [prompt]
        })
        
        # Generate streaming response
        if len(messages) == 1:
            # Single message, use generate_content
            response = model.generate_content(
                prompt,
                stream=True
            )
        else:
            # Chat with history
            chat = model.start_chat(history=messages[:-1])
            response = chat.send_message(
                messages[-1]["parts"][0],
                stream=True
            )
        
        # Stream tokens
        for chunk in response:
            try:
                # Check if we have text in this chunk
                if chunk.text:
                    yield chunk.text
            except (ValueError, AttributeError, IndexError):
                # This chunk might be empty or blocked
                # We skip and continue to the next chunk
                continue
                
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        yield f"I encountered an error while processing your question. Please try again."


def generate_response_sync(
    question: str,
    context: str,
    chat_history: Optional[List[Dict[str, str]]] = None
) -> str:
    """
    Generate non-streaming response.
    
    Args:
        question: User question
        context: Retrieved context
        chat_history: Optional previous messages
        
    Returns:
        Complete response text
    """
    model = _get_model()
    
    if not context or not context.strip():
        return get_no_context_response()
    
    prompt = format_rag_prompt(context=context, question=question)
    
    try:
        response = model.generate_content(prompt)
        try:
            return response.text
        except ValueError:
            # Handle blocked/empty response
            if response.candidates:
                reason = response.candidates[0].finish_reason
                logger.warning(f"Response blocked or empty. Finish reason: {reason}")
            return "I'm sorry, I couldn't generate a response for that. It might have been blocked or is empty."
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        return "I encountered an error while processing your question. Please try again."
