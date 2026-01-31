"""
Chat Router
SSE-based chat endpoint for RAG, Search, and Chat modes.
"""
import json
import logging
import os
import shutil
import tempfile
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Header
from fastapi.responses import StreamingResponse
from bson import ObjectId
from bson.errors import InvalidId

from app.db.mongodb import get_collection
from app.db.models import UserModel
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
from app.auth.dependencies import get_current_user
from app.ai.router import route_query
from app.ai.stt import stt_service
from app.ai.visuals import extract_visualization

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])

async def get_or_create_conversation(
    session_id: str | None,
    conversation_id: Optional[str],
    user_id: str,
    document_ids: List[str]
) -> Conversation:
    """Get existing conversation or create new one."""
    conversations = get_collection("conversations")
    
    if conversation_id:
        try:
            obj_id = ObjectId(conversation_id)
            conv = await conversations.find_one({"_id": obj_id, "user_id": user_id})
            if conv:
                conv["id"] = str(conv.pop("_id"))
                return Conversation(**conv)
        except InvalidId:
            pass
    
    # Create new conversation
    # session_id here might be a client-side session ID or we just use user_id primarily
    # The original requirement said "Fetch chat history based on user_id and session_id".
    
    conv = Conversation(
        session_id=session_id or str(ObjectId()),
        user_id=user_id,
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
    
    return list(reversed(history))

@router.post("/chat/audio")
async def chat_audio(
    file: UploadFile = File(...),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Transcribe uploaded audio file to text.
    Returns: {"text": "transcribed text"}
    """
    # Save temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{file.filename}") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name
        
    try:
        text = stt_service.transcribe(tmp_path)
        return {"text": text}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

@router.post("/chat")
async def chat(
    request: ChatRequest,
    current_user: UserModel = Depends(get_current_user)
):
    """
    Chat endpoint with SSE streaming.
    Supports RAG, Search, and general Chat based on Router decision.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Get or create conversation
    # We use user_id from token. session_id from request (optional client session tracker)
    conversation = await get_or_create_conversation(
        session_id=request.session_id,
        conversation_id=request.conversation_id,
        user_id=current_user.id,
        document_ids=request.document_ids or []
    )
    
    # Save user message
    await save_message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=request.question
    )
    
    # Router Decision
    has_docs = bool(request.document_ids)
    mode = route_query(request.question, has_documents=has_docs)
    logger.info(f"Router Decision: {mode} (Docs available: {has_docs})")
    
    # Retrieve context only if RAG
    context = ""
    sources = []
    if mode == "rag":
        retrieval_result = retrieve_context(
            query=request.question,
            document_ids=request.document_ids
        )
        context = retrieval_result.context
        # Format sources
        for src in retrieval_result.sources:
            sources.append({
                "document_id": src["document_id"],
                "document_name": "", # lookup if needed
                "chunk_id": src.get("chunk_id"),
                "page_number": src.get("page_number"),
                "relevance_score": src.get("relevance_score", 0)
            })
            
    # Get chat history
    history = await get_chat_history(conversation.id)
    
    async def event_generator():
        full_response = []
        
        try:
            # Stream tokens
            async for token in generate_response_stream(
                question=request.question,
                context=context,
                chat_history=history,
                mode=mode
            ):
                full_response.append(token)
                data = json.dumps({"content": token})
                yield f"data: {data}\n\n"
            
            complete_response = "".join(full_response)
            
            # Post-process for visualization
            final_text, visualization = extract_visualization(complete_response)
            
            # Save assistant message
            # If we extracted visualization, we might want to store it in metadata?
            # For now we save the raw text (which might have the JSON block stripped or kept? 
            # extract_visualization returns clean text. 
            # Ideally we save the CLEAN text + metadata.)
            
            message = await save_message(
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=final_text, # Save cleaner text
                sources=sources
            )
            
            # Send completion event
            done_payload = {
                "conversation_id": conversation.id,
                "message_id": message.id,
                "sources": sources,
                "mode": mode,
                "visualization": visualization
            }
            yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"
            
        except Exception as e:
            logger.error(f"Error in chat stream: {e}", exc_info=True)
            error_data = json.dumps({"error": str(e)})
            yield f"event: error\ndata: {error_data}\n\n"
            
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )

@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    session_id: Optional[str] = None,
    current_user: UserModel = Depends(get_current_user)
):
    """List conversations for the current user."""
    conversations = get_collection("conversations")
    
    # query by user_id
    query = {"user_id": current_user.id}
    if session_id:
        query["session_id"] = session_id
        
    cursor = conversations.find(query).sort("updated_at", -1)
    
    convs = []
    async for conv in cursor:
        conv["id"] = str(conv.pop("_id"))
        convs.append(Conversation(**conv))
    
    return ConversationListResponse(
        conversations=convs,
        total=len(convs)
    )

@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str, 
    limit: int = 50,
    current_user: UserModel = Depends(get_current_user)
):
    """Get messages for a conversation (owned by user)."""
    # Verify ownership
    conversations = get_collection("conversations")
    try:
        obj_id = ObjectId(conversation_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid ID")
        
    conv = await conversations.find_one({"_id": obj_id, "user_id": current_user.id})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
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
async def delete_conversation(
    conversation_id: str,
    current_user: UserModel = Depends(get_current_user)
):
    """Delete a conversation."""
    try:
        obj_id = ObjectId(conversation_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid ID")
    
    conversations = get_collection("conversations")
    # Check ownership
    conv = await conversations.find_one({"_id": obj_id, "user_id": current_user.id})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    messages = get_collection("chat_messages")
    await messages.delete_many({"conversation_id": conversation_id})
    await conversations.delete_one({"_id": obj_id})
    
    return {"message": "Conversation deleted"}
