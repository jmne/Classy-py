from datetime import datetime
from typing import Optional, Any, List
from uuid import UUID

from pydantic import BaseModel


class ImageDeleteRequest(BaseModel):
    image_ids: List[UUID]


class ImageResponse(BaseModel):
    id: UUID
    user_uid: str
    image_metadata: Optional[Any] = None
    created_at: datetime

    class Config:
        from_attributes = True
