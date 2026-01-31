# Prompt Utilities
# Loads prompts from YAML files

import yaml
from pathlib import Path
from functools import lru_cache
from typing import Dict, Any


PROMPTS_DIR = Path(__file__).parent


@lru_cache()
def load_prompt_file(filename: str) -> Dict[str, Any]:
    """Load a YAML prompt file."""
    filepath = PROMPTS_DIR / filename
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_chat_prompts() -> Dict[str, Any]:
    """Get chat prompts."""
    return load_prompt_file("chat.yaml")


def get_system_prompt(mode: str = "rag") -> str:
    """Get the system prompt for chat."""
    prompts = get_chat_prompts()
    
    key = f"system_{mode}"
    if key not in prompts:
        key = "system_rag" # fallback
        
    return prompts[key]["content"]


def format_rag_prompt(context: str, question: str) -> str:
    """Format the RAG user prompt with context and question."""
    prompts = get_chat_prompts()
    template = prompts["rag_user_template"]
    return template.format(context=context, question=question)


def get_no_context_response() -> str:
    """Get response when no context is found."""
    prompts = get_chat_prompts()
    return prompts["no_context_response"]


def get_insufficient_context_response(partial_answer: str) -> str:
    """Get response when context is insufficient."""
    prompts = get_chat_prompts()
    template = prompts["insufficient_context_response"]
    return template.format(partial_answer=partial_answer)
