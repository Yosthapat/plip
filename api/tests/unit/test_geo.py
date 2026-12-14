from collections.abc import Iterator

import httpx
import pytest
import respx

from app.geo.const import NOMINATIM_SEARCH_URL
from app.geo.generator import GeoUnavailableError, clear_search_cache, search_places

pytestmark = pytest.mark.u

UA = "Plip-test/1.0"

NOMINATIM_TOKYO = [
    {
        "lat": "35.6768601",
        "lon": "139.7638947",
        "name": "Tokyo",
        "display_name": "Tokyo, Japan",
        "address": {"city": "Tokyo", "country": "Japan"},
    },
    {"lat": "bad", "lon": "1", "name": "Broken"},
]


@pytest.fixture(autouse=True)
def fresh_cache() -> Iterator[None]:
    clear_search_cache()
    yield
    clear_search_cache()


@respx.mock
async def test_search_parses_results_and_caches() -> None:
    route = respx.get(NOMINATIM_SEARCH_URL).mock(return_value=httpx.Response(200, json=NOMINATIM_TOKYO))
    places = await search_places("Tokyo", UA)
    again = await search_places("  tokyo ", UA)

    assert [p.name for p in places] == ["Tokyo"]
    assert places[0].country == "Japan"
    assert places[0].lat == pytest.approx(35.67686)
    assert again == places
    assert route.call_count == 1
    request = route.calls[0].request
    assert request.headers["User-Agent"] == UA
    assert request.url.params["format"] == "jsonv2"


@respx.mock
async def test_nominatim_errors_become_unavailable() -> None:
    respx.get(NOMINATIM_SEARCH_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(GeoUnavailableError):
        await search_places("Osaka", UA)


@respx.mock
async def test_near_biases_the_search_with_a_viewbox() -> None:
    route = respx.get(NOMINATIM_SEARCH_URL).mock(return_value=httpx.Response(200, json=NOMINATIM_TOKYO))
    await search_places("Tokyo", UA)
    await search_places("Tokyo", UA, near=(35.6762, 139.6503))

    assert route.call_count == 2  # a different place is a different cache entry
    assert "viewbox" not in route.calls[0].request.url.params
    assert route.calls[1].request.url.params["viewbox"] == "138.65,36.68,140.65,34.68"
