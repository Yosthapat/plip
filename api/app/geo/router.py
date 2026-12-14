from typing import Annotated

from fastapi import APIRouter, Query

from app.deps import CurrentUserDep, SettingsDep
from app.errors import AppError, ErrorCode
from app.geo.const import QUERY_MAX_LENGTH, QUERY_MIN_LENGTH
from app.geo.generator import GeoUnavailableError, search_places
from app.geo.handler import PlaceOut

router = APIRouter(tags=["geo"])


@router.get("/geo/search", response_model=list[PlaceOut])
async def geo_search(
    q: Annotated[str, Query(min_length=QUERY_MIN_LENGTH, max_length=QUERY_MAX_LENGTH)],
    _user: CurrentUserDep,
    settings: SettingsDep,
) -> list[PlaceOut]:
    try:
        return await search_places(q.strip(), settings.nominatim_user_agent)
    except GeoUnavailableError:
        raise AppError(ErrorCode.UPSTREAM_UNAVAILABLE, "Place search is unavailable right now.") from None
