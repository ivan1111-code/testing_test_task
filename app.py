from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel, EmailStr
from typing import Optional
import uuid

app = FastAPI()


USERS: dict[str, dict] = {}
TOKENS: dict[str, str] = {}



class RegisterRequest(BaseModel):
    username: str
    password: str
    email: EmailStr
    name: str


class LoginRequest(BaseModel):
    username: str
    password: str


class UpdateProfileRequest(BaseModel):
    email: Optional[EmailStr] = None
    name: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileResponse(BaseModel):
    username: str
    email: str
    name: str



def get_current_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    username = TOKENS.get(token)
    if not username or username not in USERS:
        raise HTTPException(status_code=401, detail="Invalid token")
    return USERS[username]


@app.post("/api/register", status_code=201, response_model=TokenResponse)
def register(payload: RegisterRequest):
    if payload.username in USERS:
        raise HTTPException(status_code=409, detail="Username already exists")

    USERS[payload.username] = {
        "username": payload.username,
        "password": payload.password,
        "email": payload.email,
        "name": payload.name,
    }

    token = str(uuid.uuid4())
    TOKENS[token] = payload.username
    return {"access_token": token, "token_type": "bearer"}


@app.post("/api/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = USERS.get(payload.username)
    if not user or user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = str(uuid.uuid4())
    TOKENS[token] = payload.username
    return {"access_token": token, "token_type": "bearer"}


@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(user: dict = Depends(get_current_user)):
    return {"username": user["username"], "email": user["email"], "name": user["name"]}


@app.put("/api/profile", response_model=ProfileResponse)
def update_profile(payload: UpdateProfileRequest, user: dict = Depends(get_current_user)):
    if payload.email is not None:
        user["email"] = payload.email
    if payload.name is not None:
        user["name"] = payload.name
    return {"username": user["username"], "email": user["email"], "name": user["name"]}


@app.delete("/api/profile", status_code=200)
def delete_profile(user: dict = Depends(get_current_user)):
    USERS.pop(user["username"], None)
    for t in [t for t, u in TOKENS.items() if u == user["username"]]:
        TOKENS.pop(t, None)
    return {"detail": "deleted"}