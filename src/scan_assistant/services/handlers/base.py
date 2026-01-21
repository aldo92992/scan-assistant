from abc import ABC, abstractmethod
from typing import Any, Dict, Union

from pydantic import BaseModel

from src.scan_assistant.models.domain import Brand, Account
from src.scan_assistant.services.llm.gateway import LLMGateway


class BaseInferenceHandler(ABC):
    """Abstract base class for inference handlers."""

    def __init__(self, llm_gateway_inference: callable, openai_api: callable):
        """Initialize handler with LLM dependencies.
        
        Args:
            llm_gateway_inference: LLMGateway inference callable
            openai_api: OpenAI API instance (optional, depending on handler)
        """
        self._inference = llm_gateway_inference
        self._openai = openai_api

    @abstractmethod
    async def run(
        self,
        data: Union[Brand, list[Account], BaseModel, Any],
        inference_option: str,
        accept_language: str = "en",
        free: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        """Handle the inference request."""
        pass

    def _create_response(
        self, result: Any, inference_cost: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create standardized response format."""
        return {
            "result": result,
            "inference_cost": inference_cost,
        }
