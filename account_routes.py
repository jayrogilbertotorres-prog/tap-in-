"""Staging account HTTP endpoints; enable only with private durable storage."""
import os
import re
import time
import threading
from pathlib import Path
from collections import OrderedDict
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel
import accounts
from account_mail import send_login_link

router = APIRouter()
COOKIE = "__Host-tapin_session"
attempts = OrderedDict()
guard = threading.Lock()

def origin_check(request):
    if request.headers.get("origin") != os.environ.get("TAPIN_PUBLIC_ORIGIN", "").rstrip("/"):
        raise HTTPException(403, "Invalid origin")

def throttle(key, seconds):
    now = time.monotonic()
    with guard:
        while attempts and next(iter(attempts.values())) < now - 900:
            attempts.popitem(last=False)
        if key in attempts and now - attempts[key] < seconds:
            raise HTTPException(429, "Try again later")
        if len(attempts) >= 10000:
            raise HTTPException(429, "Try again later")
        attempts[key] = now
        attempts.move_to_end(key)

class EmailInput(BaseModel):
    email: str
class TokenInput(BaseModel):
    token: str

@router.get("/account")
def page():
    return FileResponse(Path(__file__).with_name("account.html"), headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY"})

@router.post("/api/account/request")
def request_link(data: EmailInput, request: Request, response: Response):
    origin_check(request)
    response.headers["Cache-Control"] = "no-store"
    email = data.email.strip().lower()
    if len(email)>254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",email):
        raise HTTPException(400,"Invalid email")
    throttle(("ip",request.client.host if request.client else "unknown"),10)
    throttle(("email",email),60)
    try:
        token = accounts.issue_email_token(email)
        send_login_link(email,token)
    except Exception:
        raise HTTPException(503,"Email service unavailable")
    return {"ok":True}

@router.post("/api/account/verify")
def verify(data: TokenInput, request: Request, response: Response):
    origin_check(request)
    throttle(("verify",request.client.host if request.client else "unknown"),1)
    session = accounts.redeem_email_token(data.token)
    if not session:
        raise HTTPException(400,"Invalid or expired link")
    response.headers["Cache-Control"]="no-store"
    response.set_cookie(COOKIE,session,max_age=86400,httponly=True,secure=True,samesite="strict",path="/")
    return {"ok":True}

@router.get("/api/account/me")
def me(request: Request,response: Response):
    response.headers["Cache-Control"]="no-store"
    return accounts.current_account(request.cookies.get(COOKIE))

@router.post("/api/account/logout")
def logout(request: Request,response: Response):
    origin_check(request)
    accounts.revoke_session(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE,path="/",secure=True,httponly=True,samesite="strict")
    response.headers["Cache-Control"]="no-store"
    return {"ok":True}

@router.get("/api/account/members")
def members(request: Request,response: Response,limit: int=50,offset: int=0):
    response.headers["Cache-Control"]="no-store"
    try:
        return accounts.owner_members(request.cookies.get(COOKIE),limit,offset)
    except PermissionError:
        raise HTTPException(403,"Owner access required")
