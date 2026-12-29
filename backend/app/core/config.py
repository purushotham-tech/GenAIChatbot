from dotenv import load_dotenv
import os

load_dotenv()

OPENAI_API_KEY = os.getenv("GROQ_API_KEY")

MONGODB_URL = os.getenv(
    "MONGODB_URL",
    "mongodb://localhost:27017"
)

MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE",
    "genai_chatbot"
)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"

# Access token configuration
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Refresh token configuration
REFRESH_TOKEN_EXPIRE_DAYS = 7