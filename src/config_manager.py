import os
import json
import yaml
import re
from typing import Any, Dict

class ConfigManager:
    """
    Loads, validates, and merges configuration from YAML/JSON files.
    Supports environment variable substitution.
    """
    def __init__(self, config_paths=None):
        self.config = {}
        if config_paths:
            for path in config_paths:
                self.load_config(path)

    def load_config(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Config file not found: {path}")
        with open(path, 'r', encoding='utf-8') as f:
            if path.endswith('.yaml') or path.endswith('.yml'):
                data = yaml.safe_load(f)
            elif path.endswith('.json'):
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported config file type: {path}")
        data = self._substitute_env_vars(data)
        self.merge_config(data)
        return data

    def merge_config(self, override: Dict[str, Any]) -> None:
        def merge(dct, merge_dct):
            for k, v in merge_dct.items():
                if (k in dct and isinstance(dct[k], dict) and isinstance(v, dict)):
                    merge(dct[k], v)
                else:
                    dct[k] = v
        merge(self.config, override)

    def _substitute_env_vars(self, data):
        if isinstance(data, dict):
            return {k: self._substitute_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._substitute_env_vars(i) for i in data]
        elif isinstance(data, str):
            return re.sub(r'\$\{([^}]+)\}', lambda m: os.environ.get(m.group(1), m.group(0)), data)
        else:
            return data

    def get(self, key, default=None):
        return self.config.get(key, default)

    def as_dict(self):
        return self.config
