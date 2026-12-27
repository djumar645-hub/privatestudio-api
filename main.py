from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from config import settings
from database import Base, engine, get_db
from ffmpeg_worker import cut_clip
import models

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)


class ProjectCreate(BaseModel):
    name: str


class ProjectUpdate(BaseModel):
    name: str


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()


@app.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = models.Project(name=payload.name)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@app.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.name = payload.name
    db.commit()
    db.refresh(project)
    return project


@app.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()


class ClipCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    source_url: str | None = None
    start_sec: float = Field(0.0, ge=0.0)
    end_sec: float = Field(..., gt=0.0)


class ClipOut(ClipCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    status: str = "queued"
    output_path: str | None = None


@app.post(
    "/projects/{project_id}/clips",
    response_model=ClipOut,
    status_code=status.HTTP_201_CREATED,
)
def create_clip(project_id: int, payload: ClipCreate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if payload.end_sec <= payload.start_sec:
        raise HTTPException(status_code=422, detail="end_sec must be greater than start_sec")

    clip = models.Clip(
        project_id=project_id,
        title=payload.title,
        source_url=payload.source_url,
        start_sec=payload.start_sec,
        end_sec=payload.end_sec,
        status="queued",
    )
    db.add(clip)
    db.commit()
    db.refresh(clip)
    return clip


@app.get("/projects/{project_id}/clips", response_model=list[ClipOut])
def list_clips(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return db.query(models.Clip).filter(models.Clip.project_id == project_id).all()


@app.delete("/clips/{clip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_clip(clip_id: int, db: Session = Depends(get_db)):
    clip = db.query(models.Clip).filter(models.Clip.id == clip_id).first()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    db.delete(clip)
    db.commit()


@app.post("/clips/{clip_id}/render", response_model=ClipOut)
def render_clip(clip_id: int, db: Session = Depends(get_db)):
    clip = db.query(models.Clip).filter(models.Clip.id == clip_id).first()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")

    if not clip.source_url:
        raise HTTPException(status_code=400, detail="Clip has no source_url")

    clip.status = "processing"
    db.commit()
    db.refresh(clip)

    output_file = Path("data/renders") / f"clip_{clip.id}.mp4"
    try:
        cut_clip(
            input_path=clip.source_url,
            output_path=str(output_file),
            start_sec=clip.start_sec,
            end_sec=clip.end_sec,
        )
    except Exception as exc:
        clip.status = "failed"
        db.commit()
        db.refresh(clip)
        raise HTTPException(status_code=500, detail="Clip rendering failed") from exc

    clip.output_path = str(output_file)
    clip.status = "done"
    db.commit()
    db.refresh(clip)
    return clip