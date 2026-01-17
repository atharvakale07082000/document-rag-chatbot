"""
Tests for Prompt Loading
"""
import pytest
from app.prompts import (
    get_system_prompt,
    format_rag_prompt,
    get_no_context_response,
    get_chat_prompts,
)


class TestPromptLoading:
    """Tests for prompt loading from YAML."""
    
    def test_load_chat_prompts(self):
        """Test loading chat prompts."""
        prompts = get_chat_prompts()
        
        assert prompts is not None
        assert "system" in prompts
        assert "rag_user_template" in prompts
        assert "no_context_response" in prompts
    
    def test_get_system_prompt(self):
        """Test getting system prompt."""
        prompt = get_system_prompt()
        
        assert prompt is not None
        assert len(prompt) > 0
        assert "document" in prompt.lower()
    
    def test_format_rag_prompt(self):
        """Test formatting RAG prompt with context."""
        context = "AI is artificial intelligence."
        question = "What is AI?"
        
        prompt = format_rag_prompt(context=context, question=question)
        
        assert context in prompt
        assert question in prompt
    
    def test_no_context_response(self):
        """Test no context response."""
        response = get_no_context_response()
        
        assert response is not None
        assert len(response) > 0
        assert "couldn't find" in response.lower() or "not" in response.lower()
