#represents the intent to create a story.When job is finished, story is created.
#frontend_> submits job->frontend polls backend for status->
#if job is done then backend can send story data to frontend

from sqlalchemy import Column,Integer,String,DateTime
from sqlalchemy.sql import func

from db.database import Base

class StoryJob(Base):
    __tablename__ = "story_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True)
    session_id = Column(String, index=True)
    theme = Column(String)
    status= Column(String)
    story_id=Column(Integer, nullable=True)
    error=Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)