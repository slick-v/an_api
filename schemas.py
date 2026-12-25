# schemas.py
from pydantic import BaseModel, ConfigDict,EmailStr

# Fields the client sends
class NoteCreate(BaseModel):
    title: str
    content: str = ""

# Fields the API sends back
class NoteResponse(NoteCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)  # lets Pydantic read SQLAlchemy objects


# USER
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    model_config = ConfigDict(from_attributes=True)


# TOKEN
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"