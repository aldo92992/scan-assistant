from enum import Enum, unique


@unique
class PromptsEnum(Enum):
    SCAN_ASSISTANT = "scanAssistant"
    CHAT_RESPONSE = "chatResponse"


@unique
class OriginEnum(Enum):
    PRODUCT = "PRODUCT"
    SERVICE = "SERVICE"
    OTHER = "OTHER"


@unique
class MediaContentEnum(Enum):
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
    TEXT = "TEXT"


@unique
class TokideaTypeEnum(Enum):
    ORGANIC = "ORGANIC"
    INORGANIC = "INORGANIC"
    
@unique
class Genders(Enum):
    MALE = "male"
    FEMALE = "female"
