import os, tempfile, subprocess, json
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
from .core import Store, Conflict, ROOT, POLICIES
from .agent import propose

class Case(BaseModel):
    description:str=Field(min_length=1,max_length=1500)
    scenario:Literal["normal","retry","crash","always_fail"]="normal"
    planner:Literal["fixture","model"]="fixture"
class Decision(BaseModel):
    approve:bool
class Work(BaseModel):
    case_id:str=Field(min_length=16,max_length=16)
    token:str=Field(min_length=32,max_length=32)

def create_app(db=None,clock=None):
    store=Store(db or os.environ.get("RELAY_DB",str(ROOT/"relayproof.db")), **({"clock":clock} if clock else {}))
    app=FastAPI(title="RelayProof",version="0.1.0")
    app.state.store=store
    @app.get("/")
    def index(): return FileResponse(ROOT/"web/index.html")
    @app.get("/app.js")
    def js(): return FileResponse(ROOT/"build/app.js",media_type="application/javascript")
    @app.get("/style.css")
    def style(): return FileResponse(ROOT/"web/style.css",media_type="text/css")
    @app.get("/api/state")
    def state(): return store.snapshot()
    @app.get("/api/policies")
    def policies(): return POLICIES
    @app.post("/api/cases",status_code=201)
    def create(case:Case):
        try: p=propose(case.description,case.planner)
        except Exception as exc: raise HTTPException(422,"Planner unavailable or malformed proposal") from exc
        return {"case_id":store.submit(case.description,p["action"],p["cents"],case.scenario),"proposal":p}
    @app.post("/api/cases/{id}/decision")
    def decide(id:str,decision:Decision):
        try: store.decide(id,decision.approve)
        except Conflict as exc: raise HTTPException(409,str(exc)) from exc
        return {"ok":True}
    @app.post("/api/worker/lease")
    def lease(): return store.lease()
    @app.post("/api/worker/execute")
    def execute(work:Work):
        try: return store.execute(work.case_id,work.token)
        except Conflict as exc: raise HTTPException(409,str(exc)) from exc
    @app.get("/api/trace",response_class=PlainTextResponse)
    def trace(): return store.export()
    @app.get("/api/inspect")
    def inspect():
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"trace.tsv"; f.write_text(store.export(),encoding="utf-8")
            result=subprocess.run([str(ROOT/"build/trace-inspect"),str(f)],capture_output=True,text=True,timeout=5)
            if result.returncode not in (0,1): raise HTTPException(500,"Inspector failed")
            return json.loads(result.stdout)
    return app

def main():
    import uvicorn
    uvicorn.run(create_app(),host="127.0.0.1",port=int(os.environ.get("RELAY_PORT","8000")))
if __name__=="__main__": main()
