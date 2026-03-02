import hashlib
import hmac

from fastapi import APIRouter, HTTPException, status

from app.core.auth import Role, create_access_token
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# Demo users — in production, use bcrypt and store in database
DEMO_USERS = {
    "admin": {"password_hash": _hash_pw("admin"), "role": Role.SUPER_ADMIN},
    "operator": {"password_hash": _hash_pw("operator"), "role": Role.OPERATOR},
    "viewer": {"password_hash": _hash_pw("viewer"), "role": Role.VIEWER},
}


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    user = DEMO_USERS.get(body.username)
    if not user or not hmac.compare_digest(_hash_pw(body.password), user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = create_access_token({"sub": body.username, "role": user["role"].value})
    return TokenResponse(access_token=token)
