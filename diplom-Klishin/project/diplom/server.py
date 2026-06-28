from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import subprocess, jwt, os
from datetime import datetime, timedelta, timezone

app = FastAPI()

# ── Настройки ────────────────────────────────────────
JWT_SECRET  = os.getenv("JWT_SECRET",       "change-me-please")
JWT_ALGO    = "HS256"
JWT_EXPIRE  = int(os.getenv("JWT_EXPIRE",   "480"))   # минут (8 часов)
ADMIN_LOGIN = os.getenv("ADMIN_LOGIN",      "admin")
ADMIN_PASS  = os.getenv("ADMIN_PASSWORD",   "admin123")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# ── Схемы ─────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str

class CommandRequest(BaseModel):
    command: str

# ── Вспомогательные функции ───────────────────────────
def create_token(username: str) -> str:
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)

def verify_token(creds: HTTPAuthorizationCredentials = Depends(security)):
    token = creds.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Токен истёк, войдите снова")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=403, detail="Недействительный токен")

# ── Эндпоинты ─────────────────────────────────────────
@app.get("/")
def health():
    return {"status": "ok"}

@app.post("/auth/login")
def login(req: LoginRequest):
    if req.username != ADMIN_LOGIN or req.password != ADMIN_PASS:
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = create_token(req.username)
    return {
        "token": token,
        "expires_in": JWT_EXPIRE * 60,
        "username": req.username,
    }

@app.post("/run")
def run_command(req: CommandRequest, username: str = Depends(verify_token)):
    command = req.command.strip()
    if not command:
        raise HTTPException(status_code=400, detail="Команда не может быть пустой")

    wrapped = f"nsenter -t 1 -m -u -i -n -p -- bash -c {repr(command)}"

    try:
        result = subprocess.run(
            wrapped,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return {
            "stdout":     result.stdout,
            "stderr":     result.stderr,
            "returncode": result.returncode,
        }
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Команда выполнялась слишком долго")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
