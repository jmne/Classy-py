import uuid
from datetime import datetime

from sqlalchemy import String, LargeBinary, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserImage(Base):
    __tablename__ = "user_images"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True,
                                          default=uuid.uuid4)
    user_uid: Mapped[str] = mapped_column(String, index=True, nullable=False)
    image_data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    # Using JSON type for metadata, flexible for "str" or "json" requirements
    image_metadata: Mapped[dict | list | str] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
