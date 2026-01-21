from pathlib import Path
from typing import Any, Dict
import yaml
from jinja2 import Environment, BaseLoader, select_autoescape
from loguru import logger

class PromptManager:
    """
    Manages loading and rendering of prompts from YAML files.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PromptManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._prompts: Dict[str, Any] = {}
        self._env = Environment(
            loader=BaseLoader(),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        # Path relative to this file: src/scan_assistant/core/prompt_manager.py -> src/scan_assistant/resources/prompts
        self._resource_path = Path(__file__).parent.parent / "resources" / "prompts"
        self._load_all_prompts()
        self._initialized = True

    def _load_all_prompts(self):
        """Load all YAML files from the resources/prompts directory."""
        if not self._resource_path.exists():
            logger.warning(f"Prompt directory not found: {self._resource_path}")
            return

        for yaml_file in self._resource_path.glob("*.yaml"):
            try:
                with open(yaml_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    if data:
                        self._prompts.update(data)
                logger.info(f"Loaded prompts from {yaml_file.name}")
            except Exception as e:
                logger.error(f"Failed to load prompts from {yaml_file.name}: {e}")

    def get_prompt(self, prompt_key: str, **kwargs) -> str:
        keys = prompt_key.split(".")
        value = self._prompts

        try:
            for k in keys:
                value = value[k]
        except (KeyError, TypeError):
            logger.error(f"Prompt key not found: {prompt_key}")
            raise KeyError(f"Prompt key '{prompt_key}' not found.")

        if not isinstance(value, str):
            raise ValueError(f"Prompt key '{prompt_key}' does not point to a string.")

        try:
            template = self._env.from_string(value)
            return template.render(**kwargs)
        except Exception as e:
            logger.error(f"Failed to render prompt '{prompt_key}': {e}")
            raise

    def reload(self):
        self._prompts.clear()
        self._load_all_prompts()
