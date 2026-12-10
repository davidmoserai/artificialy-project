"""Request and response bodies of the HTTP API."""

from pydantic import BaseModel

from app.domain.map import Map


class ErrorResponse(BaseModel):
    detail: str


class MapSummary(BaseModel):
    rows: int
    cols: int
    walkable_tiles: int

    @classmethod
    def of(cls, floor_map: Map) -> "MapSummary":
        return cls(
            rows=floor_map.rows,
            cols=floor_map.cols,
            walkable_tiles=floor_map.walkable_tile_count,
        )
