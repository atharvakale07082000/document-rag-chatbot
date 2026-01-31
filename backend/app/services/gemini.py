import google.generativeai as genai
from app.config import get_settings
import logging
import json
from typing import List, Dict, Optional, AsyncGenerator
from app.prompts import get_system_prompt, format_rag_prompt, get_no_context_response
from app.ai.visuals import get_visualization_prompt_addition, extract_visualization
from app.ai.tools import get_gemini_client, get_search_tool
from google.genai import types

logger = logging.getLogger(__name__)

async def generate_response_stream(
    question: str,
    context: str = "",
    chat_history: Optional[List[Dict[str, str]]] = None,
    mode: str = "rag"
) -> AsyncGenerator[str, None]:
    """
    Generate streaming response using Gemini.
    """
    settings = get_settings()
    
    # Configure tools and system prompt based on mode
    system_instruction = get_system_prompt(mode=mode)
    system_instruction += get_visualization_prompt_addition()

    use_search = (mode == "search")
    
    client = get_gemini_client()
    
    # Prepare tools
    tools = []
    if use_search:
        tools.append(get_search_tool())

    # Construct prompt
    if mode == "rag":
        prompt = format_rag_prompt(context=context, question=question) if context else question
    else:
        prompt = question

    config = types.GenerateContentConfig(
        tools=tools if tools else None,
        system_instruction=system_instruction
    )

    try:
        # Build messages for history
        history = []
        if chat_history:
            for msg in chat_history[-4:]:
                role = "model" if msg["role"] == "assistant" else "user"
                content = msg["content"] or "" # Ensure content is string
                if content:
                    # New SDK might handle history differently, but typically it's list of Content or dicts
                    # For simple generation we pass contents. 
                    # But for chat usage, we need to check if we use chat session or just generate_content with history.
                    # client.models.generate_content matches stateless request usually.
                    # To maintain history, we can pass list of contents.
                    history.append(types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=content)]
                    ))
        
        # Add current message to history/contents for stateless generation
        contents = history + [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]

        response = client.models.generate_content_stream(
            model=settings.gemini_model,
            contents=contents,
            config=config
        )
            
        for chunk in response:
            try:
                if chunk.text:
                    yield chunk.text
            except Exception:
                continue
                
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        yield f"Error: {str(e)}"
