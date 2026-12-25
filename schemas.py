# schemas.py
from pydantic import BaseModel, ConfigDict,EmailStr,Field

# Fields the client sends
# Fields the client sends (limits are checked here)
class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(default="", max_length=10_000)
    

# Fields the API sends back
# Fields the API sends back (no limits, so old notes still load)
class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    model_config = ConfigDict(from_attributes=True)


# USER
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    model_config = ConfigDict(from_attributes=True)


# TOKEN
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"