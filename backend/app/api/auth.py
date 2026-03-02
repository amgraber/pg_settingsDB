from fastapi import APIRouter, HTTPException, status
from passlib.context import CryptContext

from app.core.auth import Role, create_access_token
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Demo users — in production, store in database
DEMO_USERS = {
    "admin": {
        "password_hash": pwd_context.hash("admin"),
        "role": Role.SUPER_ADMIN,
    },
    "operator": {
        "password_hash": pwd_context.hash("operator"),
        "role": Role.OPERATOR,
    },
    "viewer": {
        "password_hash": pwd_context.hash("viewer"),
        "role": Role.VIEWER,
    },
}


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    user = DEMO_USERS.get(body.username)
    if not user or not pwd_context.verify(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = create_access_token({"sub": body.username, "role": user["role"].value})
    return TokenResponse(access_token=token)
