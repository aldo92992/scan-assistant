from typing import Any, Annotated, Union

from fastapi import APIRouter, Depends, Header, HTTPException
from loguru import logger

from src.scan_assistant.models.domain import Brand
from src.scan_assistant.services.coordinator import CoordinatorService
from src.scan_assistant.utils.enums import PromptsEnum

router = APIRouter()

# Dependency for service
def get_coordinator_service():
    return CoordinatorService()

@router.post("/{inference_option}")
async def create_inference(
    inference_option: str,
    data: Brand, # Assuming Body is Brand model matching request
    accept_language: Annotated[Union[str, None], Header()] = "en",
    service: CoordinatorService = Depends(get_coordinator_service),
) -> Any:
    """
    Generate inference based on the provided option.
    For Scan Assistant, usage: POST /inference/scanAssistant
    """
    try:
        # Validate option
        # We can loosely check or let service handle it.
        # But if it's NOT scanAssistant, maybe 404?
        # The user wants ONLY scanAssistant functionality.
        if inference_option != PromptsEnum.SCAN_ASSISTANT.value:
            raise HTTPException(status_code=400, detail=f"Only {PromptsEnum.SCAN_ASSISTANT.value} is supported.")

        result = await service.create_inference(
            data=data,
            inference_option=inference_option,
            accept_language=accept_language or "en",
        )
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Inference error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
