from typing import Union, Any, Dict
from loguru import logger
from pydantic import BaseModel

from src.scan_assistant.models.domain import Brand, Account
from src.scan_assistant.services.handlers.scan_assistant import ScanAssistantHandler
from src.scan_assistant.services.llm.gateway import LLMGateway
from src.scan_assistant.services.llm.openai import OpenAIAPI
from src.scan_assistant.utils.enums import PromptsEnum


class CoordinatorService:
    """
    Main coordinator for inference requests.
    Routes requests to specialized handlers.
    (Formerly InferenceService)
    """

    def __init__(self):
        self.__llm_gateway = LLMGateway()
        # self.__inference_callable = self.__llm_gateway.inference # Bind method
        # Using lambda or direct binding? LLMGateway.inference is async.
        # handlers expect a callable.
        
        self.__openai = OpenAIAPI()
        
        # Initialize handlers
        self._handlers = {
            PromptsEnum.SCAN_ASSISTANT: ScanAssistantHandler(
                self.__llm_gateway.inference, self.__openai
            )
        }
        
    async def create_inference(
        self,
        data: Union[Brand, Any],
        inference_option: str,
        accept_language: str = "en",
        free: bool = False,
    ) -> Dict[str, Any]:
        """
        Create inference based on the specified option.
        """
        logger.info(f"Received inference request: {inference_option}")
        
        # Convert string option to Enum if needed, or stick to string if handlers use keys directly.
        # The map uses PromptsEnum.SCAN_ASSISTANT (which is 'scanAssistant').
        
        try:
            # Flexible matching: try Enum lookup, else assume string key
            handler_key = None
            try:
                handler_key = PromptsEnum(inference_option)
            except ValueError:
                 # If not in Enum, maybe it's just not supported or a legacy key
                 logger.warning(f"Inference option '{inference_option}' not found in PromptsEnum.")
                 pass

            handler = self._handlers.get(handler_key)
            
            if not handler:
                raise ValueError(f"No handler found for option: {inference_option}")

            result = await handler.run(
                data=data,
                inference_option=inference_option,
                accept_language=accept_language,
                free=free
            )
            
            # Result is already a dict or final response
            # ScanAssistantHandler returns dict or just content?
            # It returns `result_resp.get("inference")` which is `ChatResponse` dict usually { "response": "..." }
            
            # The API endpoint expects a JSON response.
            return result

        except Exception as e:
            logger.error(f"Error in create_inference: {e}", exc_info=True)
            raise
