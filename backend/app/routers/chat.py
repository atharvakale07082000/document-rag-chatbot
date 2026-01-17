"""
Chat Router
SSE-based chat endpoint for RAG responses.
"""
import json
import logging
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from bson import ObjectId
from bson.errors import InvalidId

from app.db.mongodb import get_collection
from app.models.chat import (
    ChatRequest,
    ChatMessage,
    Conversation,
    MessageRole,
    ChatSource,
    ConversationListResponse,
)
from app.services.retrieval import retrieve_context
from app.services.gemini import generate_response_stream

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


async def get_or_create_conversation(
    session_id: str,
    conversation_id: Optional[str],
    document_ids: List[str]
) -> Conversation:
    """Get existing conversation or create new one."""
    conversations = get_collection("conversations")
    
    if conversation_id:
        try:
            obj_id = ObjectId(conversation_id)
            conv = await conversations.find_one({"_id": obj_id})
            if conv:
                conv["id"] = str(conv.pop("_id"))
                return Conversation(**conv)
        except InvalidId:
            pass
    
    # Create new conversation
    conv = Conversation(
        session_id=session_id,
        title="New Conversation",
        document_ids=document_ids
    )
    
    result = await conversations.insert_one(conv.model_dump(exclude={'id'}))
    conv.id = str(result.inserted_id)
    
    return conv


async def save_message(
    conversation_id: str,
    role: MessageRole,
    content: str,
    sources: List[dict] = None
) -> ChatMessage:
    """Save a chat message to MongoDB."""
    messages = get_collection("chat_messages")
    
    message = ChatMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sources=[ChatSource(**s) for s in (sources or [])]
    )
    
    result = await messages.insert_one(message.model_dump(exclude={'id'}))
    message.id = str(result.inserted_id)
    
    # Update conversation
    conversations = get_collection("conversations")
    await conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {
            "$set": {"updated_at": datetime.utcnow()},
            "$inc": {"message_count": 1}
        }
    )
    
    return message


async def get_chat_history(conversation_id: str, limit: int = 10) -> List[dict]:
    """Get recent chat history for context."""
    messages = get_collection("chat_messages")
    
    cursor = messages.find(
        {"conversation_id": conversation_id}
    ).sort("created_at", -1).limit(limit)
    
    history = []
    async for msg in cursor:
        history.append({
            "role": msg["role"],
            "content": msg["content"]
        })
    
    # Reverse to get chronological order
    return list(reversed(history))


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Chat endpoint with SSE streaming.
    
    Retrieves relevant context from documents and streams
    Gemini response token by token.
    
    Args:
        request: ChatRequest with question and session info
        
    Returns:
        StreamingResponse with SSE events
    """
    # Validate request
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Get or create conversation
    conversation = await get_or_create_conversation(
        session_id=request.session_id,
        conversation_id=request.conversation_id,
        document_ids=request.document_ids or []
    )
    
    # Save user message
    await save_message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=request.question
    )
    
    # Retrieve context
    retrieval_result = retrieve_context(
        query=request.question,
        document_ids=request.document_ids
    )
    
    # Get chat history for context
    history = await get_chat_history(conversation.id)
    
    async def event_generator():
        """Generate SSE events."""
        full_response = []
        
        try:
            # Stream tokens
            async for token in generate_response_stream(
                question=request.question,
                context=retrieval_result.context,
                chat_history=history
            ):
                full_response.append(token)
                # Send token event
                data = json.dumps({"token": token})
                yield f"data: {data}\n\n"
            
            # Save assistant message
            complete_response = "".join(full_response)
            
            # Format sources for saving
            sources = []
            for src in retrieval_result.sources:
                sources.append({
                    "document_id": src["document_id"],
                    "document_name": "",  # Would be populated with lookup
                    "chunk_id": src.get("chunk_id"),
                    "page_number": src.get("page_number"),
                    "relevance_score": src.get("relevance_score", 0)
                })
            
            message = await save_message(
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=complete_response,
                sources=sources
            )
            
            # Send completion event with metadata
            done_data = json.dumps({
                "conversation_id": conversation.id,
                "message_id": message.id,
                "sources": sources
            })
            yield f"event: done\ndata: {done_data}\n\n"
            
        except Exception as e:
            logger.error(f"Error in chat stream: {e}")
            error_data = json.dumps({"error": str(e)})
            yield f"event: error\ndata: {error_data}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(session_id: str):
    """
    List all conversations for a session.
    
    Args:
        session_id: User session identifier
        
    Returns:
        List of conversations
    """
    conversations = get_collection("conversations")
    
    cursor = conversations.find(
        {"session_id": session_id}
    ).sort("updated_at", -1)
    
    convs = []
    async for conv in cursor:
        conv["id"] = str(conv.pop("_id"))
        convs.append(Conversation(**conv))
    
    return ConversationListResponse(
        conversations=convs,
        total=len(convs)
    )


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str, limit: int = 50):
    """
    Get messages for a conversation.
    
    Args:
        conversation_id: Conversation ID
        limit: Maximum number of messages to return
        
    Returns:
        List of messages
    """
    messages = get_collection("chat_messages")
    
    cursor = messages.find(
        {"conversation_id": conversation_id}
    ).sort("created_at", 1).limit(limit)
    
    msgs = []
    async for msg in cursor:
        msg["id"] = str(msg.pop("_id"))
        msgs.append(ChatMessage(**msg))
    
    return {"messages": msgs, "total": len(msgs)}


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """
    Delete a conversation and its messages.
    
    Args:
        conversation_id: Conversation ID to delete
        
    Returns:
        Deletion confirmation
    """
    try:
        obj_id = ObjectId(conversation_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    
    conversations = get_collection("conversations")
    messages = get_collection("chat_messages")
    
    # Check exists
    conv = await conversations.find_one({"_id": obj_id})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Delete messages
    result = await messages.delete_many({"conversation_id": conversation_id})
    
    # Delete conversation
    await conversations.delete_one({"_id": obj_id})
    
    return {
        "message": "Conversation deleted",
        "messages_deleted": result.deleted_count
    }
