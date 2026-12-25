# models.py
from sqlalchemy import Column, Integer, String, Text,ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database import Base

# NOTES
class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    content = Column(Text, default="")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="notes")
    __table_args__ = (Index("ix_notes_owner_id_id", "owner_id", "id"),)


# USER
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)

    notes = relationship("Note", back_populates="owner", cascade="all, delete")
