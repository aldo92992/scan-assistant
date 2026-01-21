from typing import Union, List, Any
from pydantic import BaseModel, Field

class Post(BaseModel):
    id: Union[str, None] = None
    message: Union[str, None] = None
    created_time: Union[str, None] = None
    total_Comments: Union[int, None] = None
    likes: Union[int, None] = None
    shares: Union[int, None] = None


class Account(BaseModel):
    account: Union[dict, None] = None
    publications: Union[List[Post], None] = None


class Brand(BaseModel):
    # Scan Assistant specific fields
    question: Union[str, None] = None
    pages: Union[List[Any], None] = None
    spaceId: Union[str, None] = None
    since: Union[str, None] = None
    until: Union[str, None] = None
    networks: Union[List[int], None] = None
    postIds: Union[List[str], None] = None
    wordFilter: Union[List[str], None] = None
    wordFilterC: Union[List[str], None] = None
    spaceTimeZone: Union[str, None] = None
    
    # Legacy fields (might be passed but not primarily used for scan flow logic, kept for compatibility if needed)
    accounts: Union[List[dict], List[Account], None] = None
    brand: Union[dict, None] = None
