
import jwt
from datetime import datetime, timezone

from bson import ObjectId

from fastapi import (
    APIRouter,
    HTTPException,
    status,
    Response,
    Cookie,
    Depends
)

from app.schemas.auth import (
    UserRegister,
    UserResponse,
    UserLogin,
    TokenResponse
)

from app.db.mongodb import (
    users_collection,
    refresh_tokens_collection
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    get_current_user
)

from app.core.config import (
    JWT_SECRET_KEY,
    JWT_ALGORITHM
)


router = APIRouter()


# User Registration
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register_user(request: UserRegister):

    existing_user = await users_collection.find_one(
        {"email": request.email.lower()}
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    hashed_password = hash_password(request.password)

    user = {
        "name": request.name,
        "email": request.email.lower(),
        "password": hashed_password
    }

    result = await users_collection.insert_one(user)

    return {
        "id": str(result.inserted_id),
        "name": request.name,
        "email": request.email.lower()
    }


# User Login
@router.post(
    "/login",
    response_model=TokenResponse
)
async def login_user(
    request: UserLogin,
    response: Response
):

    user = await users_collection.find_one(
        {"email": request.email.lower()}
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    is_password_valid = verify_password(
        request.password,
        user["password"]
    )

    if not is_password_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    user_id = str(user["_id"])

    access_token = create_access_token(
        data={"sub": user_id}
    )

    refresh_token = create_refresh_token(
        data={"sub": user_id}
    )

    # Decode refresh token to get its JTI and expiry
    refresh_payload = jwt.decode(
        refresh_token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM]
    )

    # Store refresh token metadata in MongoDB
    await refresh_tokens_collection.insert_one({
        "jti": refresh_payload["jti"],
        "user_id": user_id,
        "expires_at": datetime.fromtimestamp(
            refresh_payload["exp"],
            tz=timezone.utc
        ),
        "revoked": False,
        "created_at": datetime.now(timezone.utc)
    })

    # Store refresh token in HttpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/v1/auth"
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# Get Logged-in User Details
@router.get("/me")
async def get_user_details(
    current_user: dict = Depends(get_current_user)
):
    return {
        "id": str(current_user["_id"]),
        "name": current_user["name"],
        "email": current_user["email"]
    }


# Refresh Access Token - Token Rotation
@router.post(
    "/refresh",
    response_model=TokenResponse
)
async def refresh_access_token(
    response: Response,
    refresh_token: str | None = Cookie(default=None)
):

    if not refresh_token:
        raise HTTPException(
            status_code=401,
            detail="Refresh token missing"
        )

    try:
        payload = jwt.decode(
            refresh_token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = payload.get("sub")
        token_type = payload.get("type")
        jti = payload.get("jti")

        if (
            token_type != "refresh"
            or not user_id
            or not jti
            or not ObjectId.is_valid(user_id)
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token"
            )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    # Check user exists
    user = await users_collection.find_one(
        {"_id": ObjectId(user_id)}
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    # Revoke the old token atomically
    old_token = await refresh_tokens_collection.find_one_and_update(
        {
            "jti": jti,
            "user_id": user_id,
            "revoked": False
        },
        {
            "$set": {
                "revoked": True,
                "revoked_at": datetime.now(timezone.utc)
            }
        },
        return_document=False
    )

    if old_token is None:
        raise HTTPException(
            status_code=401,
            detail="Refresh token already used or revoked"
        )

    # Generate new tokens
    new_access_token = create_access_token(
        data={"sub": user_id}
    )

    new_refresh_token = create_refresh_token(
        data={"sub": user_id}
    )

    new_refresh_payload = jwt.decode(
        new_refresh_token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM]
    )

    # Store new refresh token metadata
    await refresh_tokens_collection.insert_one({
        "jti": new_refresh_payload["jti"],
        "user_id": user_id,
        "expires_at": datetime.fromtimestamp(
            new_refresh_payload["exp"],
            tz=timezone.utc
        ),
        "revoked": False,
        "created_at": datetime.now(timezone.utc)
    })

    # Replace old cookie with new refresh token
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/v1/auth"
    )

    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }


# User Logout - Revoke Refresh Token
@router.post("/logout")
async def logout_user(
    response: Response,
    refresh_token: str | None = Cookie(default=None)
):

    if refresh_token:
        try:
            payload = jwt.decode(
                refresh_token,
                JWT_SECRET_KEY,
                algorithms=[JWT_ALGORITHM]
            )

            jti = payload.get("jti")

            if jti:
                await refresh_tokens_collection.update_one(
                    {
                        "jti": jti,
                        "revoked": False
                    },
                    {
                        "$set": {
                            "revoked": True,
                            "revoked_at": datetime.now(timezone.utc)
                        }
                    }
                )

        except jwt.InvalidTokenError:
            pass

    # Always clear the browser cookie
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=False,
        samesite="lax",
        path="/api/v1/auth"
    )

    return {
        "message": "Logged out successfully"
    }
