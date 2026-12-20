import hashlib
import json
import os
import secrets
import time
from pathlib import Path
from urllib.request import Request, urlopen

import sqlalchemy as sa
from fastapi import FastAPI, HTTPException, Request as Incoming, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

production = os.getenv("PRODUCTION") == "1"
app = FastAPI(openapi_url=None if production else "/openapi.json")
root = Path(__file__).parent
database = sa.engine.make_url(os.getenv("DATABASE_URL", "sqlite:///advisor.db"))
if database.drivername in ("postgres", "postgresql"):
    database = database.set(drivername="postgresql+psycopg")
if production:
    if database.drivername != "postgresql+psycopg":
        raise RuntimeError("Production requires a persistent PostgreSQL DATABASE_URL")
    if database.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
        raise RuntimeError("Set sslmode=require or stronger on the PostgreSQL connection")
engine = sa.create_engine(database, pool_pre_ping=True)
metadata = sa.MetaData()
users = sa.Table(
    "students",
    metadata,
    sa.Column("email", sa.String(254), primary_key=True),
    sa.Column("salt", sa.String(32)),
    sa.Column("digest", sa.String(128)),
    sa.Column("profile", sa.JSON),
    sa.Column("plan", sa.JSON),
    sa.Column("session", sa.String(64), unique=True),
    sa.Column("expires", sa.BigInteger),
)
metadata.create_all(engine)
duration = 86400 * 7


@app.middleware("http")
async def protect(request: Incoming, call_next):
    if request.method == "POST" and request.headers.get("X-Advisor") != "1":
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
    return response


@app.get("/healthz")
def readiness():
    with engine.connect() as db:
        db.execute(sa.select(users.c.email).limit(0))
    return {"status": "ok"}


@app.get("/")
def home():
    return FileResponse(root / "index.html")


class Credentials(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=10, max_length=128)


class Signup(Credentials):
    fullName: str = Field(min_length=1, max_length=70)
    currentClass: str = Field(max_length=40)
    state: str = Field(max_length=50)
    stream: str = Field(max_length=40)


class Plan(BaseModel):
    answers: dict[int, int] = Field(default_factory=dict, max_length=25)
    colleges: list[int] = Field(default_factory=list, max_length=5)
    deadlines: list[tuple[str, str]] = Field(default_factory=list, max_length=40)


def digest(password, salt):
    return hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=2**15,
        r=8,
        p=3,
        maxmem=64 * 1024**2,
    ).hex()


def session_id(token):
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(email, response):
    token = secrets.token_urlsafe(32)
    with engine.begin() as db:
        db.execute(
            users.update()
            .where(users.c.email == email)
            .values(session=session_id(token), expires=int(time.time()) + duration)
        )
    response.set_cookie(
        "advisor",
        token,
        httponly=True,
        samesite="strict",
        secure=production or os.getenv("HTTPS_ONLY") == "1",
        max_age=duration,
    )
    return {"ok": True}


@app.post("/api/register")
def register(data: Signup, response: Response):
    salt = secrets.token_hex(16)
    email = data.email.lower()
    password_hash = digest(data.password, salt)
    try:
        with engine.begin() as db:
            db.execute(
                users.insert().values(
                    email=email,
                    salt=salt,
                    digest=password_hash,
                    profile=data.model_dump(exclude={"email", "password"}),
                    plan=Plan().model_dump(),
                )
            )
    except sa.exc.IntegrityError:
        raise HTTPException(409, "Email already registered")
    return sign_in(email, response)


@app.post("/api/login")
def login(data: Credentials, response: Response):
    email = data.email.lower()
    with engine.connect() as db:
        row = db.execute(users.select().where(users.c.email == email)).first()
    attempt = digest(data.password, row.salt if row else "00" * 16)
    if not row or not secrets.compare_digest(attempt, row.digest):
        raise HTTPException(401, "Check your email and password")
    return sign_in(email, response)


def active(request):
    return sa.and_(
        users.c.session == session_id(request.cookies.get("advisor", "")),
        users.c.expires > int(time.time()),
    )


@app.get("/api/me")
def me(request: Incoming):
    with engine.connect() as db:
        row = db.execute(users.select().where(active(request))).first()
    return {**row.profile, **row.plan} if row else None


@app.post("/api/logout")
def logout(request: Incoming, response: Response):
    with engine.begin() as db:
        db.execute(users.update().where(active(request)).values(session=None))
    response.delete_cookie("advisor")
    return {}


@app.post("/api/plan")
def save(request: Incoming, plan: Plan):
    if plan.answers and (
        set(plan.answers) != set(range(1, 26))
        or any(v not in range(5) for v in plan.answers.values())
    ):
        raise HTTPException(400, "Invalid answers")
    if any(len(name) > 100 or len(date) > 10 for name, date in plan.deadlines):
        raise HTTPException(400, "Invalid deadline")
    with engine.begin() as db:
        if not db.execute(
            users.update().where(active(request)).values(plan=plan.model_dump())
        ).rowcount:
            raise HTTPException(401, "Please sign in again")
    return {}


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=800)
    career: str = Field(max_length=100)


@app.post("/api/ask")
def ask(request: Incoming, data: Question):
    if not me(request):
        raise HTTPException(401, "Sign in to ask Gemini")
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(503, "Gemini is offline. Use the career plans below.")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    prompt = (
        "Give concise career guidance for an Indian student. Avoid guarantees and "
        "unverified deadlines. Answer in the question language. Career: "
        + data.career
        + "\nQuestion: "
        + data.question
    )
    req = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urlopen(req, timeout=20) as result:
            return {
                "reply": json.load(result)["candidates"][0]["content"]["parts"][0][
                    "text"
                ]
            }
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, "Gemini is unavailable. Try again later.")


@app.get("/{asset}")
def static_file(asset: str):
    if asset not in {"app.js", "style.css", "planner.js"}:
        raise HTTPException(404)
    return FileResponse(root / asset)
