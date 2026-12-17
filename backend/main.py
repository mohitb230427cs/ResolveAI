"""ResolveAI API with an isolated fictional workspace per browser."""
from contextlib import asynccontextmanager
from typing import Literal, Annotated
import os, secrets, re
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from . import store, agent

@asynccontextmanager
async def lifespan(app):store.init();yield
app=FastAPI(title="ResolveAI API",version="1.0.0",lifespan=lifespan)

@app.middleware("http")
async def session(request:Request,call_next):
    # Only fictional demo records. Session is opaque, not an authenticated staff identity.
    if request.url.path.startswith("/api/"):
        origin=request.headers.get("origin")
        if request.method not in ("GET","HEAD","OPTIONS") and origin:
            from urllib.parse import urlparse
            if urlparse(origin).netloc!=request.headers.get("host"):
                return JSONResponse({"detail":"Cross-origin mutation rejected"},status_code=403)
        sid=request.cookies.get("resolveai_sid","")
        fresh=not re.fullmatch(r"[a-f0-9]{64}",sid)
        if fresh:sid=secrets.token_hex(32)
        request.state.sid=sid
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        if fresh:response.set_cookie("resolveai_sid",sid,httponly=True,samesite="strict",secure=os.getenv("COOKIE_SECURE","false").lower()=="true",max_age=86400)
        return response
    return await call_next(request)

Short=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=80)]
Subject=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=120)]
Message=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=2000)]
class TicketInput(BaseModel):
    customer:Short
    subject:Subject
    message:Message
    priority:Literal["normal","high"]="normal"
class ReviewInput(BaseModel):
    decision:Literal["approve","reject"]

def find(tickets,id):
    for t in tickets:
        if t["id"]==id:return t
    raise HTTPException(404,"Ticket not found")

@app.get("/api/health")
def health():return {"app":"resolveai","status":"ok","llm_configured":agent.llm_configured(),"orchestrator":"langgraph" if agent.GRAPH else "sequential","database":"postgresql" if store.postgres() else "sqlite"}
@app.get("/api/tickets")
def tickets(req:Request):
    with store.workspace(req.state.sid) as t:return t
@app.get("/api/knowledge")
def knowledge():return agent.DOCS
@app.post("/api/tickets",status_code=201)
def create(payload:TicketInput,req:Request):
    with store.workspace(req.state.sid) as tickets:
        id="RA-"+str(max([1000]+[int(t["id"].split("-")[1]) for t in tickets])+1)
        t={**payload.model_dump(),"id":id,"status":"open","created_at":store.stamp(),"timeline":[]}
        store.event(t,"Ticket created","Customer");tickets.insert(0,t);return t

@app.post("/api/tickets/{id}/run")
def run(id:str,req:Request):
    with store.workspace(req.state.sid) as tickets:
        t=find(tickets,id)
        if t["status"]!="open":raise HTTPException(409,"Only open tickets can run the agent.")
        t.update(agent.resolve(t));store.event(t,"Policy checked; knowledge retrieved","Agent")
        store.event(t,"Agent resolved with source" if t["status"]=="resolved" else "Escalated for human approval","Agent")
        return t

@app.post("/api/tickets/{id}/review")
def review(id:str,payload:ReviewInput,req:Request):
    with store.workspace(req.state.sid) as tickets:
        t=find(tickets,id)
        if t["status"]!="review":raise HTTPException(409,"This ticket is not awaiting review.")
        if payload.decision=="approve":
            t.update(status="resolved",resolved_by="human",action="Human reviewed");store.event(t,"Reviewer marked ticket resolved; no external action executed","Human")
        else:
            t.update(status="open",action="Returned for review");t.pop("resolved_by",None);store.event(t,"Reviewer returned ticket to inbox","Human")
        return t
@app.post("/api/monitor")
def monitor(req:Request):
    with store.workspace(req.state.sid) as tickets:return {"flagged":store.monitor(tickets)}
@app.post("/api/reset")
def reset(req:Request):
    with store.workspace(req.state.sid) as tickets:tickets[:]=store.seed()
    return {"reset":True}

app.mount("/",StaticFiles(directory=store.ROOT/"dist",html=True),name="frontend")
