"""Private aggregate analytics, separate from public gameplay coaching."""
import os
import secrets
from contextlib import closing
from fastapi import Depends, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

security = HTTPBasic(auto_error=False)

def install(app, connect, visitor_id, base):
    def owner(credentials: HTTPBasicCredentials = Depends(security)):
        secret = os.getenv("TAPIN_ADMIN_PASSWORD", "")
        if len(secret) < 24:
            raise HTTPException(503, "Owner dashboard not configured")
        valid = credentials is not None and secrets.compare_digest(credentials.username.encode(), b"owner") and secrets.compare_digest(credentials.password.encode(), secret.encode())
        if not valid:
            raise HTTPException(401, "Owner authentication required", headers={"WWW-Authenticate": 'Basic realm="TapIn Owner"'})

    def init(db):
        db.execute("""CREATE TABLE IF NOT EXISTS visitor_days (
            visitor TEXT NOT NULL, day TEXT NOT NULL,
            visits INTEGER NOT NULL DEFAULT 1, last_seen TEXT NOT NULL,
            PRIMARY KEY(visitor, day))""")

    @app.post("/api/visit", status_code=204)
    def visit(x_tapin_visitor: str = Header(...)):
        visitor = visitor_id(x_tapin_visitor)
        with closing(connect()) as db, db:
            init(db)
            db.execute("""INSERT INTO visitor_days(visitor,day,visits,last_seen)
                VALUES (?,date('now'),1,datetime('now'))
                ON CONFLICT(visitor,day) DO UPDATE SET visits=visits+1,last_seen=datetime('now')""", (visitor,))

    @app.get("/admin", dependencies=[Depends(owner)], response_class=HTMLResponse)
    def dashboard():
        return HTMLResponse((base / "admin.html").read_text(encoding="utf-8"), headers={"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"})

    @app.get("/api/admin/stats", dependencies=[Depends(owner)])
    def stats():
        from fastapi.responses import JSONResponse
        with closing(connect()) as db, db:
            init(db)
            def scalar(sql):
                return db.execute(sql).fetchone()[0]
            data = {
                "unique_browsers": scalar("SELECT COUNT(DISTINCT visitor) FROM visitor_days"),
                "page_loads": scalar("SELECT COALESCE(SUM(visits),0) FROM visitor_days"),
                "today_browsers_utc": scalar("SELECT COUNT(*) FROM visitor_days WHERE day=date('now')"),
                "recent_browsers": scalar("SELECT COUNT(DISTINCT visitor) FROM visitor_days WHERE last_seen>=datetime('now','-15 minutes')"),
                "completed_reviews": scalar("SELECT COALESCE(SUM(count),0) FROM reviews"),
                "saved_reviews": scalar("SELECT COUNT(*) FROM coaching_reviews"),
                "registered_users": None,
                "daily": [{"day": row[0], "browsers": row[1], "loads": row[2]} for row in db.execute("SELECT day,COUNT(*),SUM(visits) FROM visitor_days GROUP BY day ORDER BY day DESC LIMIT 30")]
            }
        return JSONResponse(data, headers={"Cache-Control":"no-store"})
