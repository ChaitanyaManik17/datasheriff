import asyncio
import uuid
import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from .database import get_db, create_all_tables, create_incident, list_incidents, get_incident, update_incident_status, add_agent_trace

class WatchdogState:
    def __init__(self):
        self.is_running = False
        self.last_check = None
        self.task: Optional[asyncio.Task] = None

watchdog_state = WatchdogState()
active_websockets = {}

async def watchdog_task():
    while watchdog_state.is_running:
        watchdog_state.last_check = datetime.datetime.utcnow().isoformat()
        await asyncio.sleep(10)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_all_tables()
    watchdog_state.is_running = True
    watchdog_state.task = asyncio.create_task(watchdog_task())
    yield
    watchdog_state.is_running = False
    if watchdog_state.task:
        watchdog_state.task.cancel()
        try:
            await watchdog_state.task
        except asyncio.CancelledError:
            pass

app = FastAPI(title="DataSheriff API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class IncidentResponse(BaseModel):
    id: str
    urn: str
    status: str
    details: Optional[dict] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    class Config:
        from_attributes = True

class TriggerRequest(BaseModel):
    urn: str
    details: Optional[dict] = None

class ApprovalRequest(BaseModel):
    approved: bool
    comments: Optional[str] = None

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/api/incidents", response_model=List[IncidentResponse])
async def get_incidents(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    incidents = await list_incidents(db, skip=skip, limit=limit)
    return incidents

@app.get("/api/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident_by_id(incident_id: str, db: AsyncSession = Depends(get_db)):
    incident = await get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident

@app.post("/api/incidents/trigger", response_model=IncidentResponse)
async def trigger_incident(req: TriggerRequest, db: AsyncSession = Depends(get_db)):
    incident_id = f"inc-{uuid.uuid4().hex[:8]}"
    incident = await create_incident(db, incident_id, req.urn, req.details or {})
    return incident

@app.post("/api/incidents/{incident_id}/approve")
async def approve_incident(incident_id: str, req: ApprovalRequest, db: AsyncSession = Depends(get_db)):
    status = "resolved" if req.approved else "failed"
    incident = await update_incident_status(db, incident_id, status, {"approval_comments": req.comments})
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"status": status, "message": "Approval processed"}

@app.get("/api/incidents/{incident_id}/artifacts")
async def get_incident_artifacts(incident_id: str, db: AsyncSession = Depends(get_db)):
    incident = await get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"incident_id": incident_id, "artifacts": {"fix_script": "def fix_data(): pass"}}

@app.get("/api/watchdog/status")
async def get_watchdog_status():
    return {
        "is_running": watchdog_state.is_running,
        "last_check": watchdog_state.last_check
    }

@app.post("/api/watchdog/start")
async def start_watchdog():
    if watchdog_state.is_running:
        return {"status": "already running"}
    watchdog_state.is_running = True
    watchdog_state.task = asyncio.create_task(watchdog_task())
    return {"status": "started"}

@app.post("/api/watchdog/stop")
async def stop_watchdog():
    if not watchdog_state.is_running:
        return {"status": "already stopped"}
    watchdog_state.is_running = False
    if watchdog_state.task:
        watchdog_state.task.cancel()
    return {"status": "stopped"}

@app.get("/api/datahub/asset/{urn:path}")
async def get_asset(urn: str):
    return {"urn": urn, "name": urn.split(",")[-2] if "," in urn else urn, "type": "dataset"}

@app.websocket("/ws/incidents/{incident_id}")
async def websocket_endpoint(websocket: WebSocket, incident_id: str, db: AsyncSession = Depends(get_db)):
    await websocket.accept()
    if incident_id not in active_websockets:
        active_websockets[incident_id] = []
    active_websockets[incident_id].append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await add_agent_trace(db, incident_id, data)
            for ws in active_websockets[incident_id]:
                if ws != websocket:
                    await ws.send_text(data)
    except WebSocketDisconnect:
        active_websockets[incident_id].remove(websocket)
        if not active_websockets[incident_id]:
            del active_websockets[incident_id]
