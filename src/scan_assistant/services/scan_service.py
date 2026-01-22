from typing import Any, Dict, List, Optional
import aiohttp
import math
import asyncio
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.scan_assistant.core.config import cfg
from src.scan_assistant.exceptions import (
    ScanServiceException,
    ScanAPIException,
    ScanValidationException,
)


class ScanServiceConfig:
    """Configuration constants for the Scan Service."""

    # API Configuration
    DEFAULT_TIMEOUT = 30  # seconds

    # Limit Configuration
    GLOBAL_LIMIT = 200
    DEFAULT_LIMIT = 10
    MIN_SAFE_LIMIT = 3

    # Default Endpoints
    DEFAULT_POST_ENDPOINTS = ["getDetailPostAmelia"]
    DEFAULT_COMMENT_ENDPOINTS = ["getDetailCommentsAmelia"]
    DEFAULT_GENERAL_ENDPOINTS = [
        "getAccumulatePostAmelia",
        "getSpaceDataBasic",
        "getSpaceDataDifferenceBasic",
        "getDatePostAmelia",
        "getGeneralCommentsAmelia",
    ]

    # Default Metrics
    DEFAULT_METRIC = "interactions"

    # Default Metrics Lists per Endpoint
    METRICS_ACCUMULATE_POST = [
        "engagement",
        "shares",
        "comments",
        "reactions",
        "views",
        "interactions",
    ]
    METRICS_SPACE_DATA_BASIC = ["followers"]
    METRICS_SPACE_DATA_DIFFERENCE = []
    METRICS_DETAIL_POST = [
        "engagement",
        "shares",
        "comments",
        "reactions",
        "views",
        "interactions",
    ]
    METRICS_DATE_POST = []
    METRICS_DETAIL_COMMENTS = ["comments", "reactions", "interactions"]
    METRICS_GENERAL_COMMENTS = []

    # Default Questions Optimization
    DEFAULT_QUESTIONS = {
        "¿qué cuentas ganaron y perdieron más seguidores?": {
            "endpoints": ["getSpaceDataDifferenceBasic"],
            "metrics": METRICS_SPACE_DATA_DIFFERENCE,
        },
        "¿cuál es la tendencia de crecimiento y decrecimiento de seguidores?": {
            "endpoints": ["getSpaceDataDifferenceBasic"],
            "metrics": METRICS_SPACE_DATA_DIFFERENCE,
        },
        "¿qué cuenta tienen mejor posicionamiento o percepción?": {
            "endpoints": ["getSpaceDataBasic"],
            "metrics": METRICS_SPACE_DATA_BASIC,
        },
        "¿qué cuenta obtuvo mayor cantidad de visualizaciones y por qué?": {
            "endpoints": ["getAccumulatePostAmelia"],
            "metrics": METRICS_ACCUMULATE_POST,
        },
        "¿qué cuentas poseen mayor velocidad de crecimiento en interacciones?": {
            "endpoints": ["getSpaceDataDifferenceBasic"],
            "metrics": METRICS_SPACE_DATA_DIFFERENCE,
        },
        "¿qué publicaciones están dando mejores resultados?": {
            "endpoints": ["getDetailPostAmelia"],
            "metrics": METRICS_DETAIL_POST,
        },
        "¿qué tipo de publicaciones generan más conversación?": {
            "endpoints": ["getDetailPostAmelia"],
            "metrics": METRICS_DETAIL_POST,
        },
        "¿qué publicaciones generan crisis o comentarios negativos?": {
            "endpoints": [
                "getDetailPostAmelia",
                "getDetailCommentsAmelia",
            ],
            "metrics": list(set(METRICS_DETAIL_POST + METRICS_DETAIL_COMMENTS)),
        },
        "¿qué horarios son los de mayor rendimiento para publicar?": {
            "endpoints": ["getDatePostAmelia"],
            "metrics": METRICS_DATE_POST,
        },
        "¿cuál es el sentimiento general de los comentarios?": {
            "endpoints": ["getGeneralCommentsAmelia"],
            "metrics": METRICS_GENERAL_COMMENTS,
        },
        "¿qué temas están mencionando la audiencia con mayor frecuencia?": {
            "endpoints": ["getDetailCommentsAmelia"],
            "metrics": METRICS_DETAIL_COMMENTS,
        },
        "¿cuáles comentarios revelan oportunidades o problemas que debemos atender?": {
            "endpoints": ["getDetailCommentsAmelia"],
            "metrics": METRICS_DETAIL_COMMENTS,
        },
        "resumen": {
            "endpoints": DEFAULT_GENERAL_ENDPOINTS,
            "metrics": list(
                set(
                    METRICS_ACCUMULATE_POST
                    + METRICS_SPACE_DATA_BASIC
                    + METRICS_SPACE_DATA_DIFFERENCE
                    + METRICS_DATE_POST
                )
            )
        }
    }


class ScanService:
    """
    Service for interacting with the Scan Dashboard API.
    Handles data retrieval, filtering, and aggregation.
    """

    def __init__(
        self,
        timeout: int = ScanServiceConfig.DEFAULT_TIMEOUT,
        global_limit: int = ScanServiceConfig.GLOBAL_LIMIT,
    ):
        self.detail_posts = ScanServiceConfig.DEFAULT_POST_ENDPOINTS
        self.detail_comments = ScanServiceConfig.DEFAULT_COMMENT_ENDPOINTS
        self.global_limit = global_limit
        self.api_base_url = cfg.scan_dashboard_api
        self.timeout = timeout
        if not self.api_base_url:
            logger.warning("SCAN_DASHBOARD_API not set, calls will fail.")

    def _validate_query(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Validate search query parameters."""
        if not isinstance(query, dict):
            raise ScanValidationException("Query must be a dictionary")
        
        return query

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _fetch_single(
        self, 
        session: aiohttp.ClientSession, 
        url: str, 
        payload: Dict[str, Any],
        headers: Dict[str, Any]
        ) -> dict[str,Any]:
        try:
            async with session.post(url, json=payload, headers=headers) as response:
                #logger.debug(f"Received response from {url}: {response}, {payload}")
                if response.status != 200:
                    text = await response.text()
                    raise ScanAPIException(
                        f"API Error {response.status}: {text}",
                        url=url,
                        status_code=response.status,
                        details={"error": text, "payload": payload}
                    )
                data = await response.json()
                #logger.debug(f"Received data from {url}: {data}")
                return data
        except aiohttp.ClientError as e:
            raise ScanAPIException(f"Network error: {str(e)}", url=url)
        except asyncio.TimeoutError:
             raise ScanAPIException(f"Timeout connecting to {url}", url=url)

    async def _fetch_data(self, urls: List[str], payloads: List[Dict[str, Any]]) -> List[Any]:
        """Fetch data concurrently from multiple endpoints."""
        headers = {"Content-Type": "application/json"}

        timeout = aiohttp.ClientTimeout(total=self.timeout)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            tasks = [
                self._fetch_single(session, url, payload, headers)
                for url, payload in zip(urls, payloads)
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        # Check for exceptions in results
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    f"Request to {urls[i]} failed: {result}",
                    exc_info=result,
                )
                raise ScanAPIException(
                    f"API request failed: {str(result)}",
                    url=urls[i],
                    details={"payload": payloads[i]},
                ) from result

        return results

    def _compute_safe_limit(self, pages: list[Any], request_max_limit: int) -> int:
        """
        Compute a safe limit per endpoint based on global limit and page count.

        This ensures the total number of items across all pages doesn't exceed
        the global limit while maintaining a minimum safe limit.

        Args:
            pages: List of pages to query.
            request_max_limit: Maximum limit requested.

        Returns:
            Safe limit to use per endpoint.
        """
        if not pages or len(pages) == 0:
            return max(request_max_limit, ScanServiceConfig.MIN_SAFE_LIMIT)

        max_by_page = math.floor(self.global_limit / len(pages))
        safe_max = min(request_max_limit, max_by_page)
        result = max(safe_max, ScanServiceConfig.MIN_SAFE_LIMIT)

        logger.debug(
            f"Computed safe limit: {result} "
            f"(pages: {len(pages)}, request_max: {request_max_limit})"
        )

        return result

    def _build_payloads(
        self,
        endpoints: list[str],
        filters: dict[str, Any],
        limit: int,
        metrics: list[str],
    ) -> list[dict[str, Any]]:
        """
        Build payloads for each endpoint.

        Args:
            endpoints: List of endpoint names.
            filters: Common filters to apply.
            limit: Item limit per endpoint.
            metrics: Metrics to sort by.

        Returns:
            List of payload dictionaries, one per endpoint.
        """
        payloads = []
        sort_metric = (
            metrics[0].lower() if metrics else ScanServiceConfig.DEFAULT_METRIC
        )

        for endpoint in endpoints:
            if endpoint in self.detail_posts:
                payload = self._build_post_payload(filters, limit, sort_metric)
            elif endpoint in self.detail_comments:
                payload = self._build_comment_payload(filters, limit, sort_metric)
            else:
                # Generic payload for unknown endpoints
                payload = self._build_generic_payload(filters, limit, sort_metric)

            payloads.append(payload)

        return payloads

    def _build_post_payload(
        self, filters: dict[str, Any], limit: int, sort_metric: str
    ) -> dict[str, Any]:
        """
        Build payload for post endpoints.

        Args:
            filters: Filters to apply.
            limit: Maximum posts to retrieve.
            sort_metric: Metric to sort by.

        Returns:
            Payload dictionary for post endpoint.
        """
        return {
            **filters,
            "maxPosts": limit,
            "sortPosts": sort_metric,
        }

    def _build_comment_payload(
        self, filters: dict[str, Any], limit: int, sort_metric: str
    ) -> dict[str, Any]:
        """
        Build payload for comment endpoints.

        Args:
            filters: Filters to apply.
            limit: Maximum comments to retrieve.
            sort_metric: Metric to sort by.

        Returns:
            Payload dictionary for comment endpoint.
        """
        return {
            **filters,
            "maxComments": limit,
            "sortComments": sort_metric,
        }

    def _build_generic_payload(
        self, filters: dict[str, Any], limit: int, sort_metric: str
    ) -> dict[str, Any]:
        """
        Build generic payload for unknown endpoints.

        Args:
            filters: Filters to apply.
            limit: Maximum items to retrieve.
            sort_metric: Metric to sort by.

        Returns:
            Generic payload dictionary.
        """
        return {
            **filters,
            "sortComments": sort_metric,
            "sortPosts": sort_metric,
        }

    async def get_data(self, query: dict[str, Any], pages: list[Any]) -> dict[str, Any]:
        """
        Retrieve data from the Scan Dashboard API.
        """
        try:
            scan_query = self._validate_query(query)
            endpoints = scan_query.get("endpoints", [])
            
            if not endpoints:
                return {}

            urls = [f"{self.api_base_url}/{endpoint}" for endpoint in endpoints]

            # Calculate safe limit
            limit = self._compute_safe_limit(
                pages, scan_query.get("limit", self.global_limit)
            )
            
            payloads = self._build_payloads(
                endpoints=endpoints,
                filters=scan_query.get("filters", {}),
                limit=limit,
                metrics=scan_query.get("metrics", [ScanServiceConfig.DEFAULT_METRIC]),
            )

            logger.info(f"Fetching {len(urls)} endpoints")
            logger.info(f"Fetching urls: {urls}")
            results = await self._fetch_data(urls, payloads)
            
            final_results = []
            for r in results:
                if isinstance(r, Exception):
                    logger.error(f"Fetch failed: {r}")
                    final_results.append({})
                else:
                    final_results.append(r)

            return dict(zip(endpoints, final_results))

        except Exception as e:
            logger.error(f"ScanService.get_data failed: {e}")
            raise ScanServiceException(f"Failed to get data: {e}")
