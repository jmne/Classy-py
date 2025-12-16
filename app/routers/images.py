import io
import json
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.image_processing import apply_retro_style
from app.models import UserImage
from app.schemas import ImageResponse

router = APIRouter(
    prefix="/images",
    tags=["images"]
)


@router.post("/")
async def upload_image(
        file: UploadFile = File(...),
        metadata: Optional[str] = Form(None),
        current_user_uid: str = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """
    Upload an image file with optional metadata and orientation.
    The image will be processed to have a retro style before saving.
    """
    # Read file content
    content = await file.read()

    # Process image to apply retro style and handle orientation
    # We run this in a threadpool to avoid blocking the async event loop with CPU-bound work
    from fastapi.concurrency import run_in_threadpool
    processed_content = await run_in_threadpool(apply_retro_style, content)

    # Process metadata
    parsed_metadata = None
    if metadata:
        try:
            parsed_metadata = json.loads(metadata)
        except json.JSONDecodeError:
            parsed_metadata = metadata  # Store as plain string if not valid JSON

    new_image = UserImage(
        user_uid=current_user_uid,
        image_data=processed_content,
        image_metadata=parsed_metadata
    )

    db.add(new_image)
    await db.commit()
    await db.refresh(new_image)

    return ImageResponse.model_validate(new_image)


@router.get("/", response_model=List[ImageResponse])
async def list_images(
        current_user_uid: str = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """
    List all images belonging to the authenticated user.
    Excludes the raw image data for performance.
    """

    from sqlalchemy.orm import defer

    query = select(UserImage).where(UserImage.user_uid == current_user_uid).options(
        defer(UserImage.image_data))
    result = await db.execute(query)
    images = result.scalars().all()

    return reversed([ImageResponse.model_validate(img) for img in images])


@router.get("/{image_id}")
async def get_image(
        image_id: str,
        current_user_uid: str = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """
    Retrieve the raw binary content of a specific image.
    """
    try:
        # We assume image_id is a UUID string
        query = select(UserImage).where(UserImage.id == image_id,
                                        UserImage.user_uid == current_user_uid)
        result = await db.execute(query)
        image_entry = result.scalar_one_or_none()
    except Exception:
        # Handle invalid UUID format
        raise HTTPException(status_code=404, detail="Image not found")

    if not image_entry:
        raise HTTPException(status_code=404, detail="Image not found")

    # serve as a stream
    return StreamingResponse(io.BytesIO(image_entry.image_data),
                             media_type="image/jpeg")


@router.delete("/{image_id}")
async def delete_image(
        image_id: UUID,
        current_user_uid: str = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """
    Delete a single image.
    """
    query = delete(UserImage).where(
        UserImage.id == image_id,
        UserImage.user_uid == current_user_uid
    )
    result = await db.execute(query)

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Image not found")

    await db.commit()

    return {"detail": "Image deleted"}
