
import json
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException
from groq import AsyncGroq

from app.core.config import OPENAI_API_KEY
from app.db.mongodb import conversations_collection
from app.services.weather_service import get_weather


# Initialize Groq client
client = (
    AsyncGroq(api_key=OPENAI_API_KEY)
    if OPENAI_API_KEY
    else None
)

MODEL_NAME = "openai/gpt-oss-120b"


# Weather tool definition
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "Get current real-world weather information "
                "for a city. Use this when the user asks about "
                "weather, temperature, rain, humidity or wind. "
                "If the user specifies a country or has already "
                "selected one during the conversation, include it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name, for example London"
                    },
                    "country": {
                        "type": "string",
                        "description": (
                            "Country name or country code, "
                            "for example United Kingdom or GB."
                        )
                    }
                },
                "required": ["city"]
            }
        }
    }
]


# Generate automatic conversation title
async def generate_conversation_title(message: str) -> str:

    if client is None:
        return message[:50]

    try:
        response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Generate a short, meaningful title "
                        "for this conversation. Use 3 to 6 words. "
                        "Return only the title."
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            temperature=1,
            max_completion_tokens=30,
            top_p=1,
            reasoning_effort="medium"
        )

        title = response.choices[0].message.content or ""

        return title.strip().strip('"')[:80] or message[:50]

    except Exception as error:
        print("Groq title generation failed:", error)
        return message[:50]


# Generate AI response with weather tool support
async def generate_ai_response(messages):

    response = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        temperature=1,
        max_completion_tokens=2048,
        top_p=1,
        reasoning_effort="medium"
    )

    assistant_message = response.choices[0].message

    # Check whether Groq requested a tool
    if assistant_message.tool_calls:

        # Add Groq's tool request to conversation messages
        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        # Execute requested tools
        for tool_call in assistant_message.tool_calls:

            function_name = tool_call.function.name

            function_args = json.loads(
                tool_call.function.arguments
            )

            if function_name == "get_weather":

                city = function_args.get("city", "").strip()

                country = function_args.get("country")

                if isinstance(country, str):
                    country = country.strip() or None
                else:
                    country = None

                if not city:

                    tool_result = {
                        "success": False,
                        "message": "Please provide a city name."
                    }

                else:

                    try:

                        # Get weather using city and optional country
                        tool_result = await get_weather(
                            city=city,
                            country=country
                        )

                    except Exception as error:

                        print("Weather tool failed:", error)

                        tool_result = {
                            "success": False,
                            "message": (
                                "Weather service is currently unavailable."
                            )
                        }

            else:

                tool_result = {
                    "success": False,
                    "message": "Unknown tool requested."
                }

            # Send tool result back to Groq
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": json.dumps(tool_result)
            })

        # Generate final natural-language response
        final_response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=1,
            max_completion_tokens=2048,
            top_p=1,
            reasoning_effort="medium"
        )

        return (
            final_response.choices[0].message.content
            or "I could not generate a response."
        )

    return (
        assistant_message.content
        or "I could not generate a response."
    )


async def process_chat(
    message: str,
    user_id: str,
    conversation_id: str | None = None
):
    now = datetime.now(timezone.utc)

    # Step 1: Create or find conversation
    is_new_conversation = conversation_id is None

    if is_new_conversation:

        conversation = {
            "user_id": user_id,
            "messages": [],
            "title": None,
            "created_at": now,
            "updated_at": now
        }

        result = await conversations_collection.insert_one(
            conversation
        )

        conversation_id = str(result.inserted_id)
        object_id = result.inserted_id

    else:

        if not ObjectId.is_valid(conversation_id):

            raise HTTPException(
                status_code=400,
                detail="Invalid conversation ID"
            )

        object_id = ObjectId(conversation_id)

        conversation = await conversations_collection.find_one(
            {
                "_id": object_id,
                "user_id": user_id
            }
        )

        if conversation is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

    # Step 2: Get previous messages
    previous_messages = conversation["messages"]

    # Step 3: Generate title for new conversation
    if is_new_conversation:

        title = await generate_conversation_title(message)

        await conversations_collection.update_one(
            {
                "_id": object_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "title": title
                }
            }
        )

    # Step 4: Store user's message
    await conversations_collection.update_one(
        {
            "_id": object_id,
            "user_id": user_id
        },
        {
            "$push": {
                "messages": {
                    "role": "user",
                    "content": message,
                    "created_at": now
                }
            },
            "$set": {
                "updated_at": now
            }
        }
    )

    # Step 5: Generate assistant response
    if client is None:

        answer = (
            f"Mock AI response: You asked '{message}'. "
            "Please configure your Groq API key."
        )

    else:

        try:

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful AI assistant. "
                        "Give clear, accurate and simple answers. "

                        "When the user asks about current weather, "
                        "use the get_weather tool. "

                        "Never invent live weather information. "

                        "WEATHER CLARIFICATION RULES: "

                        "If the weather tool returns ambiguous=true, "
                        "ask the user which country they mean. "

                        "Show all available country options clearly. "

                        "Do not guess or provide weather until "
                        "the user clarifies the location. "

                        "If the user replies with a country after "
                        "a location clarification question, use "
                        "the previous conversation context to "
                        "understand the original city. "

                        "Then call get_weather again with both "
                        "the original city and selected country. "

                        "Do not assume a country without confirmation "
                        "when the location is ambiguous."
                    )
                },
                *[
                    {
                        "role": item["role"],
                        "content": item["content"]
                    }
                    for item in previous_messages[-10:]
                ],
                {
                    "role": "user",
                    "content": message
                }
            ]

            answer = await generate_ai_response(messages)

        except Exception as error:

            print("Groq chat generation failed:", error)

            answer = (
                f"Mock AI response: You asked '{message}'. "
                "Groq service is currently unavailable."
            )

    # Step 6: Store assistant response
    response_time = datetime.now(timezone.utc)

    await conversations_collection.update_one(
        {
            "_id": object_id,
            "user_id": user_id
        },
        {
            "$push": {
                "messages": {
                    "role": "assistant",
                    "content": answer,
                    "created_at": response_time
                }
            },
            "$set": {
                "updated_at": response_time
            }
        }
    )

    # Step 7: Return response
    return {
        "conversation_id": conversation_id,
        "response": answer,
        "status": "success"
    }
