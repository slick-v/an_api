from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user

router = APIRouter(prefix="/notes", tags=["notes"])


def get_own_note(note_id: int, db: Session, user: models.User):
    note = db.query(models.Note).filter(
        models.Note.id == note_id, models.Note.owner_id == user.id
    ).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


# CREATE
@router.post("", response_model=schemas.NoteResponse)
def create_note(note: schemas.NoteCreate, db: Session = Depends(get_db),
                user: models.User = Depends(get_current_user)):
    new_note = models.Note(**note.model_dump(), owner_id=user.id)
    db.add(new_note)
    db.commit()
    db.refresh(new_note)
    return new_note


# READ (newest first, one page at a time)
@router.get("", response_model=list[schemas.NoteResponse])
def get_notes(limit: int = Query(20, ge=1, le=100), before_id: int | None = None,
              db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    query = db.query(models.Note).filter(models.Note.owner_id == user.id)
    if before_id is not None:
        query = query.filter(models.Note.id < before_id)
    return query.order_by(models.Note.id.desc()).limit(limit).all()


# UPDATE
@router.put("/{note_id}", response_model=schemas.NoteResponse)
def update_note(note_id: int, data: schemas.NoteCreate, db: Session = Depends(get_db),
                user: models.User = Depends(get_current_user)):
    note = get_own_note(note_id, db, user)
    note.title = data.title
    note.content = data.content
    db.commit()
    db.refresh(note)
    return note


# DELETE
@router.delete("/{note_id}")
def delete_note(note_id: int, db: Session = Depends(get_db),
                user: models.User = Depends(get_current_user)):
    note = get_own_note(note_id, db, user)
    db.delete(note)
    db.commit()
    return {"message": "Note deleted"}
