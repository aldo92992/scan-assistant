from typing import Annotated, List
from pydantic import BaseModel, ConfigDict, Field

NonEmptyStr = Annotated[str, Field(min_length=1)]
NonEmptyStrList = Annotated[List[NonEmptyStr], Field(min_length=1)]

class Filters(BaseModel):
    model_config = ConfigDict(extra="ignore")

    spaceId: NonEmptyStr
    since: NonEmptyStr
    until: NonEmptyStr
    networks: List[int]
    pageIds: NonEmptyStrList
    postIds: List[str]
    wordFilter: List[str]

class Evidence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    postIds: List[str]
    wordFilter: List[str]

class ScanResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    intent: NonEmptyStr
    endpoints: NonEmptyStrList
    filters: Filters
    metrics: NonEmptyStrList
    limit: int
    assumptions: NonEmptyStrList
    needs_clarification: bool
    clarification: str
    evidence: Evidence

class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    response: str
