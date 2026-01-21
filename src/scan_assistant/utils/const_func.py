import re
import os
import requests
from loguru import logger
from typing import List, Dict, Any

def clean_scan_data(data, query):
    column_list = [
        "page_id",
        "post_id",
        "username",
        "name",
        "count_posts",
        "red",
        "text",
        "type",
        "created_at",
        "sentiment",
        "maximum",
        "minimum",
        "diference",
        "percent_change",
    ]
    column_list.extend(k.lower() for k in query.get("metrics", []))

    if not data:
        return {"schema": [], "rows": []}

    list_result = []

    match data:
        case {"accumulatedPost": accumulatedPost}:
            list_result = accumulatedPost
        case {"detailPost": detailPost}:
            list_result = detailPost
        case {"detailComments": detailComments}:
            list_result = detailComments
        case {"differenceBasicData": differenceBasicData}:
            list_result = differenceBasicData
        case {"datePost": datePost}:
            list_result = datePost
        case {"accumulatedPageBasicData": accumulatedPageBasicData}:
            list_result = accumulatedPageBasicData
        case {"Type": type_items, "Gender": gender_items, "Sentiment": sentiment_items}:
            return {
                "Type": type_items,
                "Gender": gender_items,
                "Sentiment": sentiment_items,
            }
        case _:
            # If it's a list (some endpoints return direct list?)
            if isinstance(data, list):
                list_result = data
            else:
                logger.info("Pattern not matched in clean_scan_data.")
                return {"schema": [], "rows": []}

    schema = (
        list(k for k in list_result[0].keys() if k.lower() in column_list)
        if len(list_result) > 0
        else []
    )
    rows = []

    for obj in list_result:
        row = [
            obj.get(k)[:100]
            if k in ("TEXT", "text") and obj.get(k) is not None and isinstance(obj.get(k), str)
            else obj.get(k)
            for k in schema
            if k.lower() in column_list
        ]
        rows.append(row)

    return {"schema": schema, "rows": rows}


def clean_pages_data(data):
    pattern = (
        r"(PAGE_ID|USERNAME|NAME|RED):\s*(.*?)(?=,\s*(PAGE_ID|USERNAME|NAME|RED):|$)"
    )
    pages_list = []
    if isinstance(data, list):
        for pg in data:
            if isinstance(pg, str):
                matches = re.findall(pattern, pg)
                result = {key: value.strip() for key, value, _ in matches}
                pages_list.append(result)
            elif isinstance(pg, dict):
                 pages_list.append(pg)

    pages = []
    for page in pages_list:
        # Avoid KeyError if keys are missing
        username = page.get("USERNAME", page.get("username", "Unknown"))
        red = page.get("RED", page.get("red", "Unknown"))
        
        pages.append({**page, "LABEL": f"""{username} - (RED {red})"""})

    schema = list(k for k in pages[0].keys()) if len(pages) > 0 else []
    rows = []

    for obj in pages:
        row = [obj.get(k) for k in schema]
        rows.append(row)

    return {"schema": schema, "rows": rows}

def send_failed_llm_calls_to_telegram(reason: str, section: str):
    if os.getenv("PROFILE_ACTIVE") in ["test", "prod"]:
        logger.info(f"❌❌❌ SEND MSG TO BOT :: [{reason}] >> SECTION [{section}]")

        token = os.getenv("TELEGRAM_TOKEN")
        chat_id = os.getenv("TELEGRAM_CHAT_ID")
        thread_id = os.getenv("TELEGRAM_THREAD_ID")
        env = str(os.getenv("PROFILE_ACTIVE")).upper()

        url = f"https://api.telegram.org/bot{token}/sendMessage"

        text = (f"❌❌ *{env}*\n\n• {reason}\n\n• OPTION `{section}`",)

        params = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "message_thread_id": thread_id,
        }

        try:
            response = requests.post(url, data=params, timeout=5)
            if response.status_code != 200:
                raise Exception(f"Status code {response.status_code}")
        except Exception as e:
            logger.error(f"ERROR TO SEND MESSAGE TO BOT TELEGRAM :: {e}")
    else:
        logger.warning(f"DO NOT SEND TELEGRAM MESSAGE (reason: {reason})")
