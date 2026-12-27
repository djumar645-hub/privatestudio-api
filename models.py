from sqlalchemy import Column, Float, ForeignKey, Integer, String
from database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)


class Clip(Base):
    __tablename__ = "clips"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    source_url = Column(String, nullable=True)
    start_sec = Column(Float, nullable=False, default=0.0)
    end_sec = Column(Float, nullable=False)
    status = Column(String(32), nullable=False, default="queued")
    output_path = Column(String, nullable=True)
