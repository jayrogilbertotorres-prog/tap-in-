"""Development account service; not mounted until mail and storage are configured."""
import hashlib
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

SCHEMA = Path(__file__).with_name("account_schema.sql")

def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()

@contextmanager
def account_db():
    path = os.environ["TAPIN_ACCOUNT_DB"]
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db
    finally:
        db.close()

def initialize():
    with account_db() as db:
        db.executescript(SCHEMA.read_text())

def issue_email_token(email):
    # Caller must validate email syntax, throttle requests, and deliver token
    # privately by email. Never return the token in a public HTTP response.
    email = email.strip().lower()
    if not email or len(email) > 254 or "@" not in email:
        raise ValueError("Invalid email")
    token = secrets.token_urlsafe(32)
    with account_db() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO accounts(account_id,email) VALUES (?,?) ON CONFLICT(email) DO NOTHING", (str(uuid4()), email))
        account = db.execute("SELECT account_id FROM accounts WHERE email=?", (email,)).fetchone()
        now = int(time.time())
        db.execute("DELETE FROM account_email_tokens WHERE expires_at<=? OR account_id=?", (now, account["account_id"]))
        db.execute("INSERT INTO account_email_tokens(token_hash,account_id,expires_at) VALUES (?,?,?)", (digest(token),account["account_id"],now+900))
    return token

def redeem_email_token(token):
    if not isinstance(token,str) or len(token)!=43 or not token.isascii():
        return None
    session = secrets.token_urlsafe(32)
    now = int(time.time())
    with account_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT account_id FROM account_email_tokens WHERE token_hash=? AND expires_at>? AND consumed_at IS NULL",(digest(token),now)).fetchone()
        if row is None:
            return None
        account_id = row["account_id"]
        db.execute("UPDATE account_email_tokens SET consumed_at=? WHERE token_hash=?",(now,digest(token)))
        db.execute("UPDATE accounts SET verified_at=COALESCE(verified_at,CURRENT_TIMESTAMP) WHERE account_id=?",(account_id,))
        db.execute("DELETE FROM account_sessions WHERE expires_at<=?",(now,))
        db.execute("INSERT INTO account_sessions(token_hash,account_id,expires_at) VALUES (?,?,?)",(digest(session),account_id,now+86400))
    return session

def current_account(session):
    if not isinstance(session,str) or len(session)!=43 or not session.isascii():
        return None
    with account_db() as db:
        row = db.execute("SELECT a.account_id,a.email,a.role FROM accounts a JOIN account_sessions s ON a.account_id=s.account_id WHERE s.token_hash=? AND s.expires_at>? AND a.verified_at IS NOT NULL",(digest(session),int(time.time()))).fetchone()
        return dict(row) if row else None

def revoke_session(session):
    if isinstance(session,str) and len(session)==43 and session.isascii():
        with account_db() as db:
            db.execute("DELETE FROM account_sessions WHERE token_hash=?",(digest(session),))

def owner_members(session, limit=100, offset=0):
    account = current_account(session)
    if not account or account["role"]!="owner":
        raise PermissionError("Owner access required")
    with account_db() as db:
        total = db.execute("SELECT COUNT(*) FROM accounts WHERE verified_at IS NOT NULL").fetchone()[0]
        rows = db.execute("SELECT email,created_at,verified_at FROM accounts WHERE verified_at IS NOT NULL ORDER BY created_at DESC,account_id LIMIT ? OFFSET ?",(min(max(int(limit),1),100),max(int(offset),0))).fetchall()
        return {"total":total,"members":[dict(row) for row in rows]}
