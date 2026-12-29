from pymongo import AsyncMongoClient
from app.core.config import MONGODB_URL, MONGODB_DATABASE

client = AsyncMongoClient(MONGODB_URL)

database = client[MONGODB_DATABASE]

conversations_collection = database["conversations"]
users_collection = database["users"]
refresh_tokens_collection = database["refresh_tokens"]


async def connect_to_mongodb():
    await client.admin.command("ping")
    print("MongoDB connected successfully")


async def close_mongodb_connection():
    await client.close()
    print("MongoDB connection closed")
