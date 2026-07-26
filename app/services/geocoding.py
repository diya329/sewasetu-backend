"""
Geocoding service using Google Maps API.
Handles reverse geocoding and location enrichment.
"""

from dataclasses import dataclass
from typing import Optional
import httpx

from app.config import settings


@dataclass
class LocationDetails:
    """Detailed location information from geocoding."""
    
    address: str
    city: str
    district: Optional[str]
    state: str
    pincode: str
    ward: Optional[str]
    municipality: Optional[str]
    formatted_address: str


class GeocodingService:
    """Service for geocoding operations using Google Maps API."""
    
    BASE_URL = "[maps.googleapis.com](https://maps.googleapis.com/maps/api/geocode/json)"
    
    @classmethod
    async def reverse_geocode(
        cls,
        latitude: float,
        longitude: float
    ) -> Optional[LocationDetails]:
        """
        Convert coordinates to address details.
        Extracts city, state, pincode, ward, etc.
        """
        params = {
            "latlng": f"{latitude},{longitude}",
            "key": settings.GOOGLE_MAPS_API_KEY,
            "language": "en",
            "result_type": "street_address|route|locality|administrative_area_level_1|postal_code"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(cls.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
        
        if data["status"] != "OK" or not data.get("results"):
            return None
        
        result = data["results"][0]
        components = {
            comp["types"][0]: comp["long_name"]
            for comp in result.get("address_components", [])
            if comp.get("types")
        }
        
        return LocationDetails(
            address=result.get("formatted_address", ""),
            city=components.get("locality", components.get("administrative_area_level_2", "")),
            district=components.get("administrative_area_level_2"),
            state=components.get("administrative_area_level_1", ""),
            pincode=components.get("postal_code", ""),
            ward=components.get("sublocality_level_1"),
            municipality=components.get("administrative_area_level_3"),
            formatted_address=result.get("formatted_address", "")
        )
    
    @classmethod
    async def geocode_address(
        cls,
        address: str
    ) -> Optional[tuple[float, float]]:
        """Convert address to coordinates."""
        params = {
            "address": address,
            "key": settings.GOOGLE_MAPS_API_KEY,
            "region": "in"  # India bias
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(cls.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
        
        if data["status"] != "OK" or not data.get("results"):
            return None
        
        location = data["results"][0]["geometry"]["location"]
        return location["lat"], location["lng"]
