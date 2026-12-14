from pydantic import BaseModel


class PlaceOut(BaseModel):
    name: str
    label: str
    lat: float
    lng: float
    country: str | None
