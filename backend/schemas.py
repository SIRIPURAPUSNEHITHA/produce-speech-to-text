from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class TranscriptionCreate(BaseModel):
    text: str = Field(min_length=1)
    language: str = "auto"
    duration: float = 0

class TranscriptionUpdate(BaseModel):
    text: str = Field(min_length=1)
    language: str | None = None

class TranscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    language: str
    duration: float
    created_at: datetime
    updated_at: datetime
