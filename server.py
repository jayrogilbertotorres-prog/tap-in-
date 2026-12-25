"""TapIn five-review gameplay coaching prototype. Run behind HTTPS in production."""
import base64, json, os, re, sqlite3, tempfile, threading
from pathlib import Path
from uuid import UUID, uuid4
import cv2
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from openai import OpenAI

BASE = Path(__file__).resolve().parent
DB = Path(os.getenv('TAPIN_DB', str(BASE / 'reviews.sqlite3')))
MAX_BYTES = 250 * 1024 * 1024
LIMIT = 2
lock = threading.Lock()
app = FastAPI(title='TapIn AI Coaching')

def visitor_id(value):
    try: return str(UUID(value))
    except (ValueError, TypeError, AttributeError): raise HTTPException(400, 'Invalid anonymous visitor ID')

def connect():
    con = sqlite3.connect(DB, timeout=30)
    con.execute('CREATE TABLE IF NOT EXISTS reviews (visitor TEXT PRIMARY KEY, count INTEGER NOT NULL DEFAULT 0)')
    con.execute('''
        CREATE TABLE IF NOT EXISTS coaching_reviews (
            review_id TEXT PRIMARY KEY,
            visitor TEXT NOT NULL,
            created_at TEXT NOT NULL,
            clip_name TEXT NOT NULL,
            focus TEXT NOT NULL,
            analysis TEXT NOT NULL,
            markers_json TEXT NOT NULL
        )
    ''')
    con.execute('''CREATE TABLE IF NOT EXISTS tournaments (id TEXT PRIMARY KEY, name TEXT NOT NULL, game TEXT NOT NULL, format TEXT NOT NULL, event_date TEXT NOT NULL, slots INTEGER NOT NULL, created_at TEXT NOT NULL)''')
    con.execute('''CREATE TABLE IF NOT EXISTS tournament_players (id INTEGER PRIMARY KEY AUTOINCREMENT, tournament_id TEXT NOT NULL REFERENCES tournaments(id) ON DELETE CASCADE, player_name TEXT NOT NULL COLLATE NOCASE, joined_at TEXT NOT NULL, UNIQUE(tournament_id, player_name))''')
    con.execute('''CREATE TABLE IF NOT EXISTS tournament_results (tournament_id TEXT NOT NULL REFERENCES tournaments(id) ON DELETE CASCADE, match_index INTEGER NOT NULL, winner TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(tournament_id, match_index))''')
    con.execute('''
        CREATE INDEX IF NOT EXISTS idx_coaching_reviews_visitor_created
        ON coaching_reviews(visitor, created_at DESC)
    ''')
    return con

def used(visitor):
    with connect() as db:
        row=db.execute('SELECT count FROM reviews WHERE visitor=?',(visitor,)).fetchone()
    return row[0] if row else 0


@app.get('/api/reviews')
def list_saved_reviews(x_tapin_visitor: str = Header(...)):
    v = visitor_id(x_tapin_visitor)
    with connect() as db:
        rows = db.execute(
            'SELECT review_id,created_at,clip_name,focus,analysis,markers_json FROM coaching_reviews WHERE visitor=? ORDER BY created_at DESC LIMIT 100',
            (v,)
        ).fetchall()
    return {'reviews': [
        {'id':r[0], 'created_at':r[1], 'clip_name':r[2], 'focus':r[3],
         'analysis':r[4], 'markers':json.loads(r[5])}
        for r in rows
    ]}

@app.delete('/api/reviews/{review_id}')
def delete_saved_review(review_id: str, x_tapin_visitor: str = Header(...)):
    v = visitor_id(x_tapin_visitor)
    try:
        rid = str(UUID(review_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(400, 'Invalid review ID.')
    with connect() as db:
        result = db.execute('DELETE FROM coaching_reviews WHERE review_id=? AND visitor=?', (rid, v))
        if result.rowcount == 0:
            raise HTTPException(404, 'Saved review not found.')
    return {'deleted': True, 'id': rid}

@app.get('/api/tournaments')
def list_tournaments():
    with connect() as db:
        rows = db.execute('SELECT id,name,game,format,event_date,slots FROM tournaments ORDER BY created_at DESC').fetchall()
        result = []
        for row in rows:
            players = [x[0] for x in db.execute('SELECT player_name FROM tournament_players WHERE tournament_id=? ORDER BY joined_at',(row[0],)).fetchall()]
            winners = {str(x[0]):x[1] for x in db.execute('SELECT match_index,winner FROM tournament_results WHERE tournament_id=?',(row[0],)).fetchall()}
            result.append({'id':row[0],'name':row[1],'game':row[2],'format':row[3],'date':row[4],'slots':row[5],'players':players,'winners':winners})
    return {'tournaments': result}

@app.post('/api/tournaments')
async def create_tournament(request: Request):
    try: data = await request.json()
    except Exception: raise HTTPException(400, 'Invalid tournament details.')
    name = str(data.get('name','')).strip()[:60]
    game = str(data.get('game','')).strip()[:40]
    fmt = str(data.get('format',''))
    event_date = str(data.get('date',''))
    slots = data.get('slots')
    if not name or not game or fmt not in ('1v1','2v2','4v4') or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',event_date) or slots not in (4,8,16,32):
        raise HTTPException(422, 'Enter a name, game, valid date, supported format, and 4–32 player slots.')
    tournament_id = str(uuid4())
    with connect() as db:
        db.execute('INSERT INTO tournaments(id,name,game,format,event_date,slots,created_at) VALUES(?,?,?,?,?,?,datetime("now"))',
                   (tournament_id,name,game,fmt,event_date,slots))
    return {'id':tournament_id,'name':name,'game':game,'format':fmt,'date':event_date,'slots':slots,'players':[],'winners':{}}

@app.post('/api/tournaments/{tournament_id}/join')
async def join_tournament(tournament_id: str, request: Request):
    try: data = await request.json()
    except Exception: raise HTTPException(400, 'Enter a player name.')
    player = str(data.get('player_name','')).strip()[:32]
    if not player: raise HTTPException(422, 'Enter a player name.')
    with connect() as db:
        event = db.execute('SELECT slots FROM tournaments WHERE id=?',(tournament_id,)).fetchone()
        if not event: raise HTTPException(404, 'Tournament not found.')
        existing = db.execute('SELECT 1 FROM tournament_players WHERE tournament_id=? AND player_name=? COLLATE NOCASE',(tournament_id,player)).fetchone()
        if existing: return {'joined':True,'message':'You are already registered.'}
        count = db.execute('SELECT COUNT(*) FROM tournament_players WHERE tournament_id=?',(tournament_id,)).fetchone()[0]
        if count >= event[0]: raise HTTPException(409, 'This tournament is full.')
        db.execute('INSERT INTO tournament_players(tournament_id,player_name,joined_at) VALUES(?,?,datetime("now"))',(tournament_id,player))
    return {'joined':True,'player_name':player}

@app.post('/api/tournaments/{tournament_id}/matches/{match_index}')
async def report_tournament_match(tournament_id: str, match_index: int, request: Request):
    try: data = await request.json()
    except Exception: raise HTTPException(400, 'Select a match winner.')
    winner = str(data.get('winner','')).strip()[:32]
    if match_index < 0 or match_index > 15 or not winner: raise HTTPException(422, 'Invalid match result.')
    with connect() as db:
        event = db.execute('SELECT slots FROM tournaments WHERE id=?',(tournament_id,)).fetchone()
        if not event: raise HTTPException(404, 'Tournament not found.')
        players = [x[0] for x in db.execute('SELECT player_name FROM tournament_players WHERE tournament_id=? ORDER BY joined_at',(tournament_id,)).fetchall()]
        while len(players) < event[0]: players.append('Open slot')
        pair = players[match_index*2:match_index*2+2]
        if winner not in pair or winner == 'Open slot': raise HTTPException(422, 'Winner must be one of the registered players in this match.')
        db.execute('INSERT INTO tournament_results(tournament_id,match_index,winner,updated_at) VALUES(?,?,?,datetime("now")) ON CONFLICT(tournament_id,match_index) DO UPDATE SET winner=excluded.winner,updated_at=excluded.updated_at',(tournament_id,match_index,winner))
    return {'saved':True,'winner':winner}

@app.get('/')
def home(): return FileResponse(BASE/'index.html', media_type='text/html')

@app.get('/api/status')
def status(x_tapin_visitor: str = Header(...)):
    v=visitor_id(x_tapin_visitor)
    return {'ready':bool(os.getenv('OPENAI_API_KEY')),'remaining':max(0,LIMIT-used(v)),'limit':LIMIT}

def frames_from_video(filename):
    capture=cv2.VideoCapture(filename)
    if not capture.isOpened():
        raise HTTPException(422, 'Video cannot be decoded. Please upload a supported MP4 or WebM clip.')
    fps=capture.get(cv2.CAP_PROP_FPS) or 30
    count=capture.get(cv2.CAP_PROP_FRAME_COUNT)
    seconds=min(120.0,count/fps if count>0 else 120.0)
    # Analyze up to 12 evenly spread frames in the first two minutes.
    samples=min(12,max(2,int(seconds/5)+1))
    frames=[]
    for i in range(samples):
        t=seconds*i/max(1,samples-1)
        capture.set(cv2.CAP_PROP_POS_MSEC,t*1000)
        ok, frame=capture.read()
        if not ok: continue
        h,w=frame.shape[:2]
        if max(h,w)>960: frame=cv2.resize(frame,(int(w*960/max(h,w)),int(h*960/max(h,w))))
        ok,jpg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,75])
        if ok: frames.append((round(t,1),base64.b64encode(jpg.tobytes()).decode()))
    capture.release()
    if not frames: raise HTTPException(422, 'Could not extract frames from this video.')
    return frames

@app.post('/api/analyze')
async def analyze(video: UploadFile=File(...), focus: str=Form('Gameplay decisions'), x_tapin_visitor: str=Header(...)):
    v=visitor_id(x_tapin_visitor)
    if not os.getenv('OPENAI_API_KEY'): raise HTTPException(503,'AI service not connected. Set OPENAI_API_KEY on the server.')
    if used(v)>=LIMIT: raise HTTPException(403,'Both free reviews have been used in this browser.')
    # Limit file size while streaming; no raw video persisted after analysis.
    suffix=Path(video.filename or '').suffix.lower()
    if suffix not in ('.mp4','.webm','.mov','.m4v'):
        raise HTTPException(415,'Please use an MP4, WebM, or MOV video.')
    tmp=tempfile.NamedTemporaryFile(suffix=suffix,delete=False)
    try:
        size=0
        while chunk:=await video.read(1024*1024):
            size+=len(chunk)
            if size>MAX_BYTES: raise HTTPException(413,'Clip exceeds 250 MB limit.')
            tmp.write(chunk)
        tmp.close()
        frames=frames_from_video(tmp.name)
        content=[{'type':'input_text','text':(
          'You are TapIn, an FPS video-game coach. Analyze ONLY the visible frames. '
          'These are sparse screenshots, so do not invent unseen kills, audio, movements, or events. '
          'Give 3 to 5 concrete coaching observations and improvement drills. '
          'Include the sampled timestamps for claims and confidence/limitations. '
          'Provide a JSON object ONLY, with keys analysis (plain text) and markers '
          '(array of {seconds: number, note: string}). Each marker must refer to a '
          'visible frame. Do not claim exact game outcomes based on sparse frames. '
          'Player focus: '+focus[:400]+'; sampled frame times are listed next.'
        )}]
        for t,b64 in frames:
            content.append({'type':'input_text','text':f'Frame at {t:.1f} seconds'})
            content.append({'type':'input_image','image_url':'data:image/jpeg;base64,'+b64,'detail':'low'})
        response=OpenAI(timeout=65).responses.create(model=os.getenv('TAPIN_MODEL','gpt-4.1-mini'),input=[{'role':'user','content':content}],max_output_tokens=1100,store=False)
        raw=response.output_text.strip()
        raw=re.sub(r'^\x60\x60\x60(?:json)?\s*|\s*\x60\x60\x60$','',raw)
        try: result=json.loads(raw)
        except json.JSONDecodeError: result={'analysis':raw,'markers':[]}
        if not isinstance(result,dict) or not result.get('analysis'): raise HTTPException(502,'AI returned an empty review. Please retry.')
        markers=[]
        for m in result.get('markers',[]):
            if not isinstance(m,dict): continue
            try: sec=float(m.get('seconds',0))
            except (TypeError,ValueError): continue
            if sec<0 or sec>120: continue
            markers.append({'seconds':sec,'time':f'{int(sec//60)}:{int(sec%60):02d}','note':str(m.get('note',''))[:220]})
        with lock:
            with connect() as db:
                current=db.execute('SELECT count FROM reviews WHERE visitor=?',(v,)).fetchone()
                n=current[0] if current else 0
                if n>=LIMIT: raise HTTPException(403,'Two-review limit reached.')
                review_id = str(uuid4())
                from datetime import datetime, timezone
                created_at = datetime.now(timezone.utc).isoformat()
                analysis_text = str(result['analysis'])[:5500]
                markers_json = json.dumps(markers)
                db.execute('INSERT INTO reviews (visitor,count) VALUES (?,?) ON CONFLICT(visitor) DO UPDATE SET count=excluded.count',(v,n+1))
                db.execute(
                    'INSERT INTO coaching_reviews (review_id,visitor,created_at,clip_name,focus,analysis,markers_json) VALUES (?,?,?,?,?,?,?)',
                    (review_id,v,created_at,Path(video.filename or 'gameplay clip').name[:180],focus[:400],analysis_text,markers_json)
                )
        return {'review_id':review_id,'saved':True,'created_at':created_at,'analysis':analysis_text,'markers':markers,'remaining':LIMIT-(n+1)}
    finally:
        tmp.close()
        Path(tmp.name).unlink(missing_ok=True)

# Serve the public HTML section pages (Explore, Games, Tournaments) without
# exposing Python source, environment files, SQLite databases, or dotfiles.
@app.get('/{file_path:path}')
def public_page(file_path: str):
    relative = Path(file_path)
    allowed = {'.html', '.css', '.js', '.json', '.png', '.jpg', '.jpeg', '.webp', '.svg', '.ico'}
    if not file_path or any(part.startswith('.') for part in relative.parts):
        raise HTTPException(404, 'Not found')
    target = (BASE / relative).resolve()
    if not target.is_relative_to(BASE.resolve()) or not target.is_file() or target.suffix.lower() not in allowed:
        raise HTTPException(404, 'Not found')
    return FileResponse(target)
