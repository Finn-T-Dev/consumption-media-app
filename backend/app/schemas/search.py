"""Search building blocks shared by every media type."""

from pydantic import BaseModel


class SearchResponse[T: BaseModel](BaseModel):
    """One page of results, where T is the type of each result."""

    items: list[T]
    total: int
    page: int
    page_count: int
    has_next: bool


class FilterOption(BaseModel):
    id: int
    name: str
