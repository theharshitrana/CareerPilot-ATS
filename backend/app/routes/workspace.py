"""Single-user desktop recruitment workflow. Never expose on a public host."""
import json
import hashlib
import secrets
import hmac
import time
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, Field

router = APIRouter()
DB = Path(os.environ.get("CAREERPILOT_DB", str(Path(__file__).resolve().parents[2] / "workspace.sqlite3")))

@contextmanager
def database():
    with sqlite3.connect(DB) as con:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT, skills TEXT, education TEXT, experience REAL, deadline TEXT, closed INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, job_id INTEGER REFERENCES jobs(id), name TEXT NOT NULL, email TEXT NOT NULL, status TEXT DEFAULT 'Applied', UNIQUE(job_id,email));
        """)
        con.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, role TEXT NOT NULL, password TEXT NOT NULL, salt TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER REFERENCES accounts(id), expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY REFERENCES accounts(id), data TEXT NOT NULL);
        """)
        for table, column, kind in [('jobs','owner_id','INTEGER'),('applications','user_id','INTEGER'),('applications','interview','TEXT'),('applications','profile_snapshot','TEXT'),('applications','interview_at','TEXT'),('applications','interview_mode','TEXT'),('applications','interview_location','TEXT')]:
            if column not in {row[1] for row in con.execute("PRAGMA table_info("+table+")")}:
                con.execute("ALTER TABLE "+table+" ADD COLUMN "+column+" "+kind)
        yield con

class Job(BaseModel):
    title: str = Field(min_length=2,max_length=120)
    description: str = Field(min_length=2,max_length=10000)
    skills: str = Field(default="",max_length=2000)
    education: str = Field(default="",max_length=500)
    experience: float = Field(default=0,ge=0,le=60)
    deadline: date

class Application(BaseModel):
    name: str = Field(min_length=2,max_length=120)
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",max_length=254)

class Status(BaseModel):
    status: str

class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",max_length=254)
    password: str = Field(min_length=8,max_length=128)

class Registration(Credentials):
    name: str = Field(min_length=2,max_length=120)
    role: str

def digest(password,salt):
    return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def account(authorization: str = Header(default="")):
    token=authorization.removeprefix("Bearer ")
    with database() as con:
        row=con.execute("SELECT a.id,a.name,a.email,a.role FROM accounts a JOIN sessions s ON a.id=s.user_id WHERE s.token=? AND s.expires>?",(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
    if not row: raise HTTPException(401,"Sign in first.")
    return dict(row)

def employer(user=Depends(account)):
    if user["role"]!="employer": raise HTTPException(403,"Employer account required.")
    return user

def seeker(user=Depends(account)):
    if user["role"]!="seeker": raise HTTPException(403,"Job seeker account required.")
    return user

@router.post("/register",status_code=201)
def register(body:Registration):
    if body.role not in {"employer","seeker"}: raise HTTPException(422,"Invalid role.")
    salt=secrets.token_hex(16)
    with database() as con:
        try: con.execute("INSERT INTO accounts(email,name,role,password,salt) VALUES(?,?,?,?,?)",(body.email.lower(),body.name,body.role,digest(body.password,salt),salt))
        except sqlite3.IntegrityError: raise HTTPException(409,"Email already registered.")
    return {"ok":True}

@router.post("/login")
def login(body:Credentials):
    with database() as con:
        row=con.execute("SELECT * FROM accounts WHERE email=?",(body.email.lower(),)).fetchone()
        if not row or not hmac.compare_digest(row["password"],digest(body.password,row["salt"])): raise HTTPException(401,"Invalid email or password.")
        token=secrets.token_urlsafe(32)
        con.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
        con.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),row["id"],int(time.time())+86400))
        return {"token":token,"role":row["role"],"name":row["name"],"email":row["email"]}

@router.get("/me")
def me(user=Depends(account)): return user

@router.post("/logout")
def logout(authorization:str=Header(default="")):
    with database() as con: con.execute("DELETE FROM sessions WHERE token=?",(hashlib.sha256(authorization.removeprefix("Bearer ").encode()).hexdigest(),))
    return {"ok":True}

class Profile(BaseModel):
    title: str = Field(default="",max_length=120)
    skills: list[str] = Field(default_factory=list,max_length=200)
    education: str = Field(default="",max_length=4000)
    experience: str = Field(default="",max_length=4000)

@router.get("/profile")
def profile(user=Depends(seeker)):
    with database() as con:
        row=con.execute("SELECT data FROM profiles WHERE user_id=?",(user["id"],)).fetchone()
    return json.loads(row[0]) if row else Profile().model_dump()

@router.put("/profile")
def save_profile(body:Profile,user=Depends(seeker)):
    with database() as con: con.execute("INSERT INTO profiles VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data",(user["id"],body.model_dump_json()))
    return body

@router.get("/jobs")
def jobs(user=Depends(account)):
    with database() as con:
        if user["role"]=="employer": rows=con.execute("SELECT * FROM jobs WHERE owner_id=? ORDER BY id DESC",(user["id"],))
        else: rows=con.execute("SELECT * FROM jobs WHERE closed=0 AND deadline>=? AND owner_id IS NOT NULL ORDER BY id DESC",(date.today().isoformat(),))
        return [dict(row) for row in rows]

@router.post("/jobs",status_code=201)
def create_job(job: Job,user=Depends(employer)):
    if job.deadline < date.today(): raise HTTPException(422,"Deadline must not be in the past.")
    with database() as con:
        cur=con.execute("INSERT INTO jobs(title,description,skills,education,experience,deadline,owner_id) VALUES(?,?,?,?,?,?,?)",(job.title,job.description,job.skills,job.education,job.experience,job.deadline.isoformat(),user["id"]))
        return {"id":cur.lastrowid}

@router.put("/jobs/{job_id}")
def edit_job(job_id:int,job:Job,user=Depends(employer)):
    if job.deadline<date.today(): raise HTTPException(422,"Deadline must not be in the past.")
    with database() as con:
        if not con.execute("UPDATE jobs SET title=?,description=?,skills=?,education=?,experience=?,deadline=? WHERE id=? AND owner_id=?",(job.title,job.description,job.skills,job.education,job.experience,job.deadline.isoformat(),job_id,user["id"])).rowcount: raise HTTPException(404,"Job not found.")
    return {"ok":True}

@router.post("/jobs/{job_id}/close")
def close_job(job_id:int,user=Depends(employer)):
    with database() as con:
        if not con.execute("UPDATE jobs SET closed=1 WHERE id=? AND owner_id=?",(job_id,user["id"])).rowcount: raise HTTPException(404,"Job not found.")
    return {"ok":True}

@router.get("/applications")
def applications(user=Depends(account)):
    with database() as con:
        sql="SELECT a.*, j.title FROM applications a JOIN jobs j ON j.id=a.job_id"
        sql+= " WHERE j.owner_id=?" if user["role"]=="employer" else " WHERE a.user_id=?"
        return [dict(row) for row in con.execute(sql+" ORDER BY a.id DESC",(user["id"],))]

@router.post("/jobs/{job_id}/apply",status_code=201)
def apply(job_id:int,user=Depends(seeker)):
    with database() as con:
        con.execute("BEGIN IMMEDIATE")
        job=con.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
        if not job or job["owner_id"] is None: raise HTTPException(404,"Job not found.")
        if job["closed"] or job["deadline"] < date.today().isoformat(): raise HTTPException(409,"Job is closed or expired.")
        profile_row=con.execute("SELECT data FROM profiles WHERE user_id=?",(user["id"],)).fetchone()
        snapshot=profile_row[0] if profile_row else Profile().model_dump_json()
        try: con.execute("INSERT INTO applications(job_id,name,email,user_id,profile_snapshot) VALUES(?,?,?,?,?)",(job_id,user["name"],user["email"],user["id"],snapshot))
        except sqlite3.IntegrityError: raise HTTPException(409,"Application already submitted.")
    return {"ok":True}

@router.patch("/applications/{application_id}")
def status(application_id:int,body:Status,user=Depends(employer)):
    if body.status not in {"Applied","Under Review","Shortlisted","Interview","Selected","Hired","Rejected","Withdrawn"}: raise HTTPException(422,"Invalid status.")
    with database() as con:
        if not con.execute("UPDATE applications SET status=? WHERE id=? AND job_id IN (SELECT id FROM jobs WHERE owner_id=?)",(body.status,application_id,user["id"])).rowcount: raise HTTPException(404,"Application not found.")
    return {"ok":True}

class Interview(BaseModel):
    interview: str = Field(min_length=5,max_length=200)
    interview_at: datetime | None = None
    interview_mode: str = Field(default='Online',pattern='^(Online|In person|Phone)

@router.put("/applications/{application_id}/interview")
def interview(application_id:int,body:Interview,user=Depends(employer)):
    with database() as con:
        if not con.execute("UPDATE applications SET interview=?,interview_at=?,interview_mode=?,interview_location=?,status='Interview' WHERE id=? AND job_id IN (SELECT id FROM jobs WHERE owner_id=?)",(body.interview,body.interview_at.isoformat() if body.interview_at else None,body.interview_mode,body.interview_location,application_id,user["id"])).rowcount: raise HTTPException(404,"Application not found.")
    return {"ok":True}
)
    interview_location: str = Field(default='',max_length=500)

@router.put("/applications/{application_id}/interview")
def interview(application_id:int,body:Interview,user=Depends(employer)):
    with database() as con:
        if not con.execute("UPDATE applications SET interview=?,status='Interview' WHERE id=? AND job_id IN (SELECT id FROM jobs WHERE owner_id=?)",(body.interview,application_id,user["id"])).rowcount: raise HTTPException(404,"Application not found.")
    return {"ok":True}

@router.delete("/applications/{application_id}/interview")
def cancel_interview(application_id:int,user=Depends(employer)):
    with database() as con:
        if not con.execute("UPDATE applications SET interview=NULL,interview_at=NULL,interview_mode=NULL,interview_location=NULL,status=CASE WHEN status='Interview' THEN 'Under Review' ELSE status END WHERE id=? AND job_id IN (SELECT id FROM jobs WHERE owner_id=?)",(application_id,user["id"])).rowcount:
            raise HTTPException(404,"Application not found.")
    return {"ok":True}
