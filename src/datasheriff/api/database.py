import datetime
from typing import AsyncGenerator, List, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import select, String, DateTime, Text, JSON, Integer
from datasheriff.config import settings

DATABASE_URL = settings.database_url

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()

class IncidentRecord(Base):
    __tablename__ = "incidents"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    urn: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String)  # 'open', 'investigating', 'pending_approval', 'resolved', 'failed'
    details: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class AgentTraceRecord(Base):
    __tablename__ = "agent_traces"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(String, index=True)
    message: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

async def create_all_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

async def create_incident(db: AsyncSession, incident_id: str, urn: str, details: dict) -> IncidentRecord:
    db_incident = IncidentRecord(id=incident_id, urn=urn, status="open", details=details)
    db.add(db_incident)
    await db.commit()
    await db.refresh(db_incident)
    return db_incident

async def get_incident(db: AsyncSession, incident_id: str) -> Optional[IncidentRecord]:
    result = await db.execute(select(IncidentRecord).filter(IncidentRecord.id == incident_id))
    return result.scalars().first()

async def list_incidents(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[IncidentRecord]:
    result = await db.execute(select(IncidentRecord).order_by(IncidentRecord.created_at.desc()).offset(skip).limit(limit))
    return result.scalars().all()

async def update_incident_status(db: AsyncSession, incident_id: str, status: str, details_update: Optional[dict] = None) -> Optional[IncidentRecord]:
    incident = await get_incident(db, incident_id)
    if incident:
        incident.status = status
        if details_update:
            if incident.details is None:
                incident.details = {}
            incident.details.update(details_update)
        await db.commit()
        await db.refresh(incident)
    return incident

async def add_agent_trace(db: AsyncSession, incident_id: str, message: str) -> AgentTraceRecord:
    trace = AgentTraceRecord(incident_id=incident_id, message=message)
    db.add(trace)
    await db.commit()
    await db.refresh(trace)
    return trace
