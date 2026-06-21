"""환경 변수 설정과 오류 메시지를 검증합니다."""

import os
import tempfile
import unittest
from unittest.mock import patch

from app.config import ConfigurationError, load_config


class ConfigTests(unittest.TestCase):
    def test_loads_safe_defaults_without_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            values = {
                "ATTACHMENT_SAVE_DIR": os.path.join(temp_dir, "attachments"),
                "LOG_DIR": os.path.join(temp_dir, "logs"),
            }
            with patch.dict(os.environ, values, clear=True):
                config = load_config(load_env=False)

        self.assertFalse(config.use_openai)
        self.assertIsNone(config.openai_api_key)
        self.assertEqual(config.watch_interval_sec, 15)

    def test_openai_requires_key_when_enabled(self) -> None:
        with patch.dict(os.environ, {"USE_OPENAI": "true"}, clear=True):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)

    def test_watch_interval_must_be_integer(self) -> None:
        with patch.dict(os.environ, {"WATCH_INTERVAL_SEC": "fast"}, clear=True):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)


if __name__ == "__main__":
    unittest.main()
