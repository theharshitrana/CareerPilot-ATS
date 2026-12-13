"""Single-user desktop recruitment workflow. Never expose on a public host."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from fastapi import APIRouter, HTTPException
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

@router.get("/jobs")
def jobs():
    with database() as con:
        return [dict(row) for row in con.execute("SELECT * FROM jobs ORDER BY id DESC")]

@router.post("/jobs",status_code=201)
def create_job(job: Job):
    if job.deadline < date.today(): raise HTTPException(422,"Deadline must not be in the past.")
    with database() as con:
        cur=con.execute("INSERT INTO jobs(title,description,skills,education,experience,deadline) VALUES(?,?,?,?,?,?)",(job.title,job.description,job.skills,job.education,job.experience,job.deadline.isoformat()))
        return {"id":cur.lastrowid}

@router.post("/jobs/{job_id}/close")
def close_job(job_id:int):
    with database() as con:
        if not con.execute("UPDATE jobs SET closed=1 WHERE id=?",(job_id,)).rowcount: raise HTTPException(404,"Job not found.")
    return {"ok":True}

@router.get("/applications")
def applications(email: str | None = None):
    with database() as con:
        sql="SELECT a.*, j.title FROM applications a JOIN jobs j ON j.id=a.job_id"
        args=()
        if email: sql+=" WHERE lower(a.email)=?"; args=(email.lower(),)
        return [dict(row) for row in con.execute(sql+" ORDER BY a.id DESC",args)]

@router.post("/jobs/{job_id}/apply",status_code=201)
def apply(job_id:int, body:Application):
    with database() as con:
        con.execute("BEGIN IMMEDIATE")
        job=con.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
        if not job: raise HTTPException(404,"Job not found.")
        if job["closed"] or job["deadline"] < date.today().isoformat(): raise HTTPException(409,"Job is closed or expired.")
        try: con.execute("INSERT INTO applications(job_id,name,email) VALUES(?,?,?)",(job_id,body.name,body.email.lower()))
        except sqlite3.IntegrityError: raise HTTPException(409,"Application already submitted.")
    return {"ok":True}

@router.patch("/applications/{application_id}")
def status(application_id:int,body:Status):
    if body.status not in {"Applied","Under Review","Shortlisted","Interview","Selected","Rejected","Withdrawn"}: raise HTTPException(422,"Invalid status.")
    with database() as con:
        if not con.execute("UPDATE applications SET status=? WHERE id=?",(body.status,application_id)).rowcount: raise HTTPException(404,"Application not found.")
    return {"ok":True}
