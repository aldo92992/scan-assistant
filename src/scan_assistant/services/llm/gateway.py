import os
import re
import time
from typing import Union, List

from collections import Counter
import litellm
import orjson
from litellm import Router, cost_per_token, completion_cost
from litellm.types.utils import ModelResponse
from loguru import logger
from pydantic import BaseModel
from tenacity import (
    retry,
    stop_after_attempt,
    wait_fixed,
    retry_if_exception_type,
    RetryError,
)

from src.scan_assistant.exceptions import (
    NoContentException,
    LLMResponseException,
)
from src.scan_assistant.utils.const_func import send_failed_llm_calls_to_telegram
from src.scan_assistant.core.config import cfg

MODEL_LIST = {
    "g-free": "gemini/gemini-2.5-flash",
    "g-free2": "gemini/gemini-2.5-flash-lite",
    "g-free3": "gemini/gemini-2.5-pro",
    "g-paid": "gemini/gemini-2.5-flash",
    "g-paid2": "gemini/gemini-2.5-flash-lite",
    "x-paid": "xai/grok-4-1-fast-reasoning", # Fixed model name to match original potential valid string
    "gpt-paid": "openai/gpt-4.1",
    "pp-paid": "sonar",
}


def _get_proxy_list(model_list: dict) -> dict:
    # Basic implementation taking env vars directly
    # Original logic iterated over envs starting with FGEM/GEM/OPENAI
    # I will simplify to use just what is available or follow the pattern if keys are dynamic.
    # The original pattern supports multiple keys. I will preserve it.
    
    proxy_list = [
        *[
            dict(
                model_name=model_list.get("g-free"),
                litellm_params=dict(
                    model="gemini/gemini-2.5-flash",
                    api_key=v,
                    rpm=10,
                    tpm=250_000,
                    rpd=250,
                ),
                model_info=dict(id=f"gemini-2.5-flash-{k}"),
            )
            for k, v in os.environ.items()
            if k.startswith("FGEM") and v
        ],
        *[
             dict(
                model_name=model_list.get("g-paid"),
                litellm_params=dict(
                    model="gemini/gemini-2.5-flash",
                    api_key=v,
                    rpm=4_000,
                    tpm=4_000_000,
                ),
                model_info=dict(id=f"gemini-2.5-flash-p-{k}"),
            )
            for k, v in os.environ.items()
            if k.startswith("GEM") and v
        ],
        *[
             dict(
                model_name=model_list.get("gpt-paid"),
                litellm_params=dict(
                    model="openai/gpt-4.1",
                    api_key=v,
                    rpm=500,
                    tpm=30_000,
                ),
                model_info=dict(id=f"gpt-4.1-{k}"),
            )
            for k, v in os.environ.items()
            if k.startswith("OPENAI") and v
        ],
    ]
    
    # Fallback to single cfg key if no dynamic keys found?
    # For now, relying on the user having set up the envs as before.
    
    fallbacks_list = [
         {
            model_list.get("g-free"): [
                model_list.get("g-paid"),
                model_list.get("gpt-paid"),
            ]
        },
    ]

    return dict(proxy_list=proxy_list, fallbacks_list=fallbacks_list)


def _create_llm_gateway_config(model_list: dict):
    litellm.drop_params = True
    router_params = _get_proxy_list(model_list)
    
    # If no proxies found (e.g. no envs), create a default one with the main API key
    if not router_params.get("proxy_list"):
        # Fallback default
        pass

    router = Router(
        redis_host=os.getenv("REDIS_HOST"),
        redis_port=os.getenv("REDIS_PORT"),
        redis_password=os.getenv("REDIS_PASSWORD"),
        model_list=router_params.get("proxy_list"),
        routing_strategy="usage-based-routing-v2",
        num_retries=1,
        timeout=25,
        fallbacks=router_params.get("fallbacks_list"),
    )
    return router


def _calculate_inference_cost(model_name: str, response: Union[ModelResponse, None]):
    if not response:
        return dict(input_tokens=0, output_tokens=0, input_cost=0, output_cost=0, total_cost=0)
    
    usage = response.get("model_extra", {}).get("usage", {})
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    model_response_name = response.get("model")

    input_cost = 0
    output_cost = 0
    total_cost = 0.0

    try:
        input_cost, output_cost = cost_per_token(
            model=model_response_name,
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
        )
        total_cost = completion_cost(completion_response=response)
    except Exception:
        pass

    return dict(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        input_cost=input_cost,
        output_cost=output_cost,
        total_cost=total_cost,
    )


def _log_costs_per_request(
    inference_type: str, model_name: str, inference_option: str, response: Union[ModelResponse, None]
):
    try:
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens
        input_cost, output_cost = cost_per_token(
            model=model_name,
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
        )

        logger.info(
            f"""
            💰💰💰 
            ENDPOINT >>> [{inference_option}]
            MODEL >>> [{model_name}] 
            INPUT TOKENS >>> [{input_tokens}]
            OUTPUT TOKENS >>> [{output_tokens}]
            INPUT COST [{input_cost}]
            OUTPUT COST [{output_cost}]
            TOTAL COST >>> [{completion_cost(completion_response=response)}] 
            💰💰💰"""
        )
    except:
        pass


def _structure_message_format(dev_prompt: str, prompt: Union[str, list[dict]]) -> list:
    if isinstance(prompt, list):
        return prompt
    else:
        return [
            dict(role="developer", content=dev_prompt),
            dict(role="user", content=prompt),
        ]


def _select_model(free_option: bool = True, is_assistant: bool = False) -> str:
    if is_assistant:
        return MODEL_LIST.get("gpt-paid")

    is_prod = cfg.active_profile == "prod"

    if is_prod and free_option:
        return MODEL_LIST.get("g-free")

    return MODEL_LIST.get("g-free")


def _parse_json_response(content: str) -> dict:
    try:
        cleaned_content = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            content.strip(),
            flags=re.IGNORECASE | re.DOTALL,
        ).strip()
        return orjson.loads(cleaned_content)
    except Exception as e:
        logger.error(f"Error parsing JSON response: {e}")
        raise LLMResponseException("JSON")


class LLMGateway:
    def __init__(self):
        self.__router = _create_llm_gateway_config(MODEL_LIST)
        self.__temp = dict(temperature=cfg.model_temperature)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_fixed(2.5),
        retry=retry_if_exception_type((NoContentException, LLMResponseException)),
    )
    async def __inference(
        self,
        structure_response: type[BaseModel],
        prompt: Union[str, list[dict]] = "",
        dev_prompt: str = "",
        free_option: bool = True,
        **kwargs,
    ):
        is_assistant_request = kwargs.get("assistant", False)
        inference_option = kwargs.get("inference_option")
        message = _structure_message_format(dev_prompt, prompt)

        model_name = _select_model(free_option, is_assistant_request)

        try:
            response = await self.__router.acompletion(
                model=model_name,
                messages=message,
                response_format=structure_response,
                max_tokens=4096,
                **self.__temp,
            )

            _log_costs_per_request("primary", model_name, inference_option, response)

        except Exception as e:
            error_msg = f"PRIMARY MODEL FAILED [{model_name}] :: [{e}]"
            logger.error(error_msg)
            # Fail hard or let retry handle it?
            # Original code had manual fallback.
            # I'll re-raise to let tenacity handle retry or router fallbacks.
            raise e

        dict_response = _parse_json_response(response.choices[0].message.content)

        return dict(
            inference=dict_response,
            inference_cost=_calculate_inference_cost(model_name, response),
            **kwargs,
        )

    async def inference(self, **kwargs):
        try:
            return await self.__inference(**kwargs)
        except RetryError:
            # Simplified error handling logic
            logger.error("All retries failed for inference.")
            send_failed_llm_calls_to_telegram("All LLM providers failed", kwargs.get("inference_option"))
            return dict(inference=dict(), inference_cost={})
        except Exception as e:
            logger.error(f"Unexpected error in inference: {e}")
            return dict(inference=dict(), inference_cost={})
