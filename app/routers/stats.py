import json
from collections import Counter
from functools import lru_cache
from typing import List, Optional, Set

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from opencage.geocoder import OpenCageGeocode
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import UserImage

router = APIRouter(
    prefix="/stats",
    tags=["stats"]
)

# Initialize OpenCage Geocoder
geocoder = OpenCageGeocode(settings.OPENCAGE_API_KEY)


class UserStatsResponse(BaseModel):
    total_images: int
    total_locations: int
    countries_visited: List[str]
    cities_visited: List[str]
    most_frequent_city: Optional[str]
    most_recent_city: Optional[str]
    average_images_per_city: float


class LocationInfo(BaseModel):
    country: Optional[str]
    city: Optional[str]


@lru_cache(maxsize=1024)
def _reverse_geocode_sync(lat: float, lon: float) -> LocationInfo:
    """
    Synchronously reverse geocode coordinates to a country and city name.
    Cached to minimize API calls.
    """
    if not settings.OPENCAGE_API_KEY:
        return LocationInfo(country=None, city=None)

    try:
        results = geocoder.reverse_geocode(lat, lon)
        if results and len(results) > 0:
            components = results[0].get('components', {})
            country = components.get('country')

            # Extract city with fallback
            city = components.get('city')
            if not city:
                city = components.get('town')
            if not city:
                city = components.get('village')
            if not city:
                city = components.get('municipality')
            if not city:
                city = components.get('hamlet')

            return LocationInfo(country=country, city=city)
    except Exception as e:
        print(f"Geocoding error: {e}")
        return LocationInfo(country=None, city=None)
    return LocationInfo(country=None, city=None)


@router.get("/", response_model=UserStatsResponse)
async def get_user_stats(
        current_user_uid: str = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """
    Get statistics for the current user, including total images,
    countries visited, and city-based statistics.
    """
    # Fetch all images for the user, deferring the heavy image_data
    # We order by created_at desc for "most recent" logic
    query = select(UserImage).where(UserImage.user_uid == current_user_uid).options(
        defer(UserImage.image_data)
    ).order_by(UserImage.created_at.desc())

    result = await db.execute(query)
    images = result.scalars().all()

    total_images = len(images)
    unique_locations: Set[str] = set()
    countries_visited: Set[str] = set()
    city_counts: Counter = Counter()
    most_recent_city: Optional[str] = None

    for img in images:
        metadata = img.image_metadata
        if not metadata:
            continue

        # Handle metadata if it's a JSON string
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except json.JSONDecodeError:
                continue

        if not isinstance(metadata, dict):
            continue

        # Try to find location data
        # Supporting 'location' dict as per previous structure
        location = metadata.get('location')
        if not location:
            # Fallback to direct keys just in case, though user code emphasized nested
            lat = metadata.get('lat') or metadata.get('latitude')
            lon = metadata.get('lon') or metadata.get('longitude')
        else:
            lat = location.get('latitude')
            lon = location.get('longitude')

        # print(f"Metadata for image {img.id}: lat={lat}, lon={lon}")

        if lat is not None and lon is not None:
            try:
                lat_float = float(lat)
                lon_float = float(lon)

                # Create a simple location signature
                location_sig = f"{lat_float:.4f},{lon_float:.4f}"
                unique_locations.add(location_sig)

                # Resolve location
                loc_info = await run_in_threadpool(_reverse_geocode_sync, lat_float,
                                                   lon_float)

                if loc_info.country:
                    countries_visited.add(loc_info.country)

                if loc_info.city:
                    city_counts[loc_info.city] += 1
                    if most_recent_city is None:
                        most_recent_city = loc_info.city

            except (ValueError, TypeError):
                continue

    cities_visited_list = sorted(list(city_counts.keys()))
    most_frequent = city_counts.most_common(1)
    most_frequent_city_name = most_frequent[0][0] if most_frequent else None

    # Average images per city
    total_cities = len(cities_visited_list)
    avg_images = 0.0
    if total_cities > 0:
        # Sum of counts / number of unique cities
        total_city_visits = sum(city_counts.values())
        avg_images = total_city_visits / total_cities

    return UserStatsResponse(
        total_images=total_images,
        total_locations=len(unique_locations),
        countries_visited=sorted(list(countries_visited)),
        cities_visited=cities_visited_list,
        most_frequent_city=most_frequent_city_name,
        most_recent_city=most_recent_city,
        average_images_per_city=round(avg_images, 2)
    )
