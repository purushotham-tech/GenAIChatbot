
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationListResponse,
    ConversationHistoryResponse
)

from app.services.chat_service import process_chat
from app.db.mongodb import conversations_collection
from app.core.security import get_current_user


router = APIRouter()


# Send a chat message (JWT protected)
@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    response = await process_chat(
        message=request.message,
        user_id=str(current_user["_id"]),
        conversation_id=request.conversation_id
    )

    return response


# Get all conversations (JWT protected)
@router.get(
    "/conversations",
    response_model=ConversationListResponse
)
async def get_all_conversations(
    current_user: dict = Depends(get_current_user)
):
    cursor = conversations_collection.find(
        {"user_id": str(current_user["_id"])}
    ).sort(
        "updated_at", -1
    )

    conversations = []

    async for conversation in cursor:
        messages = conversation.get("messages", [])

        first_user_message = next(
            (
                message["content"]
                for message in messages
                if message["role"] == "user"
            ),
            "New Conversation"
        )

        title = conversation.get("title") or first_user_message[:50]

        conversations.append({
            "conversation_id": str(conversation["_id"]),
            "title": title,
            "updated_at": conversation.get("updated_at")
        })

    return {
        "conversations": conversations
    }


# Get conversation history (JWT protected)
@router.get(
    "/chat/{conversation_id}",
    response_model=ConversationHistoryResponse
)
async def get_conversation_history(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    conversation = await conversations_collection.find_one(
        {
            "_id": ObjectId(conversation_id),
            "user_id": str(current_user["_id"])
        }
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "conversation_id": str(conversation["_id"]),
        "messages": conversation["messages"]
    }


# Delete conversation (JWT protected)
@router.delete("/chat/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    result = await conversations_collection.delete_one(
        {
            "_id": ObjectId(conversation_id),
            "user_id": str(current_user["_id"])
        }
    )

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully"
    }


# Rename conversation (JWT protected)
@router.patch("/chat/{conversation_id}/title")
async def rename_conversation(
    conversation_id: str,
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    title = request.get("title", "").strip()

    if not title:
        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty"
        )

    if len(title) > 80:
        raise HTTPException(
            status_code=400,
            detail="Title cannot exceed 80 characters"
        )

    result = await conversations_collection.update_one(
        {
            "_id": ObjectId(conversation_id),
            "user_id": str(current_user["_id"])
        },
        {
            "$set": {
                "title": title
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation renamed successfully",
        "title": title
    }
