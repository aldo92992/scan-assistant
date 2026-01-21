import asyncio
from datetime import date
from typing import Any, Dict, List, Union

from loguru import logger
from pydantic import BaseModel

from src.scan_assistant.core.prompt_manager import PromptManager
from src.scan_assistant.exceptions import ScanServiceException
from src.scan_assistant.models.domain import Account, Brand
from src.scan_assistant.models.schemas import ChatResponse, ScanResponse
from src.scan_assistant.services.handlers.base import BaseInferenceHandler
from src.scan_assistant.services.scan_service import ScanService, ScanServiceConfig
from src.scan_assistant.utils.const_func import clean_pages_data, clean_scan_data


class ScanAssistantHandler(BaseInferenceHandler):
    """Handler for SCAN_ASSISTANT operations."""

    def __init__(self, llm_gateway_inference: callable, openai_api: callable):
        """Initialize handler with dependencies."""
        super().__init__(llm_gateway_inference, openai_api)
        self.scan_service = ScanService()
        self.prompt_manager = PromptManager()

    async def run(
        self,
        data: Union[Brand, list[Account], BaseModel, Any],
        inference_option: str,
        accept_language: str = "en",
        free: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        """Handle chat response generation."""
        speculative_task = None
        try:
            formatted_pages = clean_pages_data(data.pages)

            # 0. Start Speculative Fetching
            speculative_query = self._build_speculative_query(data)
            logger.info(f"Starting speculative fetch with query: {speculative_query}")
            speculative_task = asyncio.create_task(
                self.scan_service.get_data(speculative_query, data.pages)
            )

            # 1. Analyze user intention and generate query (Parallel with fetch)
            normalized_question = data.question.lower().strip() if data.question else ""
            default_config = ScanServiceConfig.DEFAULT_QUESTIONS.get(
                normalized_question
            )

            actual_query = {}
            if default_config:
                logger.info(
                    f"Default question matched: '{normalized_question}'. Skipping analysis."
                )
                actual_query = default_config
            else:
                messages = self._build_analysis_prompt(data, formatted_pages)
                result = await self._inference(
                    prompt=messages,
                    structure_response=ScanResponse,
                    assistant=True,
                    inference_option=inference_option,
                )
                actual_query = result.get("inference", {})

            logger.info(f"Generated query from analysis: {actual_query}")

            # 2. Resolve Data Fetch
            scan_data_dict = await self._resolve_data_fetch(
                speculative_task, speculative_query, actual_query, data.pages
            )
            
            # 3. Format retrieved data (Handle endpoints list order if possible)
            requested_endpoints = actual_query.get("endpoints", [])
            if not requested_endpoints:
                 # Fallback: take all we got
                 current_scan_data_list = list(scan_data_dict.values())
            else:
                current_scan_data_list = [
                    scan_data_dict[ep]
                    for ep in requested_endpoints
                    if ep in scan_data_dict
                ]

            formatted_data = [
                clean_scan_data(dt, actual_query) for dt in current_scan_data_list
            ]

            # 4. Generate final response
            messages_resp = self._build_response_prompt(
                data, formatted_data, formatted_pages
            )

            result_resp = await self._inference(
                prompt=messages_resp,
                structure_response=ChatResponse,
                assistant=True,
                inference_option=inference_option,
            )
            
            # Original code returns JUST the result content, not wrapped dict?
            # "return result_resp.get("inference")"
            return result_resp.get("inference")

        except ScanServiceException as e:
            logger.error(f"Scan Service error in assistant: {e.message}", exc_info=True)
            if speculative_task and not speculative_task.done():
                speculative_task.cancel()
            return {"result": f"I encountered an issue retrieving data: {e.message}"}

        except Exception as e:
            logger.error(
                f"Unexpected error in ScanAssistantHandler: {e}", exc_info=True
            )
            if speculative_task and not speculative_task.done():
                speculative_task.cancel()
            return {
                "result": "I apologize, but I couldn't process your request at this time."
            }

    async def _resolve_data_fetch(
        self,
        speculative_task: asyncio.Task,
        speculative_query: dict,
        actual_query: dict,
        pages: list,
    ) -> dict[str, Any]:
        """Resolve data fetch by waiting for speculative task and filtering results."""
        logger.info("Resolving data fetch. Relying on speculative result.")
        try:
            full_speculative_result = await speculative_task

            act_endpoints = actual_query.get("endpoints")
            if not act_endpoints:
                return full_speculative_result

            filtered_result = {
                k: v for k, v in full_speculative_result.items() if k in act_endpoints
            }
            return filtered_result

        except Exception as e:
            logger.error(
                f"Speculative fetch failed: {e}. Cannot recover without re-fetch (disabled).",
                exc_info=True,
            )
            # Fallback
            logger.warning("Attempting fallback fetch with actual query due to crash.")
            return await self.scan_service.get_data(actual_query, pages)

    def _build_speculative_query(self, data: Any) -> dict:
        """Build a default query based on available data."""
        filters = {}
        # Safely access attributes if they exist
        for field in ["spaceId", "since", "until", "networks", "postIds", "wordFilter", "wordFilterC", "spaceTimeZone"]:
            if hasattr(data, field) and getattr(data, field):
                filters[field] = getattr(data, field)

        if data.pages:
            try:
                # The prompt manager formatted pages as strings? 
                # clean_pages_data in const_func expects raw strings like "PAGE_ID: ...".
                # But here we assume data.pages is a list of strings if legacy, or objects.
                # The code: `page.split("PAGE_ID: ")[1]` implies data.pages contains raw strings.
                # I'll enable a safer extraction.
                page_ids = []
                for p in data.pages:
                    if isinstance(p, str) and "PAGE_ID:" in p:
                         page_ids.append(p.split("PAGE_ID: ")[1].split(", USERNAME")[0].strip())
                    elif isinstance(p, dict) and "pageId" in p:
                         page_ids.append(p.get("pageId"))
                
                if page_ids:
                    filters["pageIds"] = page_ids
            except Exception as e:
                logger.warning(f"Error extracting pageIds: {e}")

        endpoints = (
            ScanServiceConfig.DEFAULT_POST_ENDPOINTS
            + ScanServiceConfig.DEFAULT_COMMENT_ENDPOINTS
            + ScanServiceConfig.DEFAULT_GENERAL_ENDPOINTS
        )

        return {
            "endpoints": endpoints,
            "filters": filters,
            "limit": ScanServiceConfig.GLOBAL_LIMIT,
            "metrics": [ScanServiceConfig.DEFAULT_METRIC],
        }

    def _build_analysis_prompt(
        self, data: Any, formatted_pages: dict
    ) -> List[Dict[str, str]]:
        """Build prompt for analyzing user intention."""
        prompt_dev = self.prompt_manager.get_prompt("scan_assistant.intention_router")

        question = getattr(data, "question", "")
        spaceId = getattr(data, "spaceId", "")
        since = getattr(data, "since", "")
        until = getattr(data, "until", "")

        prompt_usr = (
            f"Current date: {date.today().strftime('%Y-%m-%d')},\n"
            f"User question: {question}, \n \n"
            f"Pages: {formatted_pages}, \n \n"
            f"SpaceId: {spaceId}\n"
            f"Since: {since}\n"
            f"Until: {until}\n"
        )

        return [
            {"role": "developer", "content": prompt_dev},
            {"role": "user", "content": prompt_usr},
        ]

    def _build_response_prompt(
        self, data: Any, formatted_data: List[dict], formatted_pages: dict
    ) -> List[Dict[str, str]]:
        """Build prompt for generating the final response."""
        prompt_dev_resp = self.prompt_manager.get_prompt(
            "scan_assistant.response_generator",
            formatted_pages=formatted_pages,
            current_date=date.today().strftime("%Y-%m-%d"),
            formatted_data=formatted_data,
        )

        question = getattr(data, "question", "")
        since = getattr(data, "since", "")
        until = getattr(data, "until", "")

        prompt_usr_resp = (
            f"User question: {question}Since: {since}\nUntil: {until}\n"
        )

        return [
            {"role": "developer", "content": prompt_dev_resp},
            {"role": "user", "content": prompt_usr_resp},
        ]
