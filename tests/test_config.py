"""자동화 환경 변수 설정과 오류 메시지를 검증합니다."""

import os
import tempfile
import unittest
from unittest.mock import patch

from app.config import ConfigurationError, load_config


class ConfigTests(unittest.TestCase):
    def test_loads_safe_defaults_without_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            values = {
                "WORK_EMAIL_ACCOUNT": "work@example.test",
                "ATTACHMENT_SAVE_DIR": os.path.join(temp_dir, "attachments"),
                "LOG_DIR": os.path.join(temp_dir, "logs"),
            }
            with patch.dict(os.environ, values, clear=True):
                config = load_config(load_env=False)

        self.assertFalse(config.use_openai)
        self.assertFalse(config.enable_auto_notion)
        self.assertFalse(config.enable_email_alert)
        self.assertEqual(config.work_email_account, "work@example.test")
        self.assertEqual(config.watch_interval_sec, 15)

    def test_openai_requires_key_when_enabled(self) -> None:
        with patch.dict(
            os.environ,
            {"USE_OPENAI": "true", "WORK_EMAIL_ACCOUNT": "work@example.test"},
            clear=True,
        ):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)

    def test_auto_notion_requires_token_and_data_source(self) -> None:
        with patch.dict(
            os.environ,
            {
                "ENABLE_AUTO_NOTION": "true",
                "WORK_EMAIL_ACCOUNT": "work@example.test",
            },
            clear=True,
        ):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)

    def test_email_alert_requires_sender_and_recipient(self) -> None:
        with patch.dict(
            os.environ,
            {
                "ENABLE_EMAIL_ALERT": "true",
                "WORK_EMAIL_ACCOUNT": "work@example.test",
            },
            clear=True,
        ):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)

    def test_loads_automatic_flow_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            values = {
                "NOTION_TOKEN": "fake-token",
                "NOTION_DATA_SOURCE_ID": "fake-data-source",
                "WORK_EMAIL_ACCOUNT": "work@example.test",
                "ALERT_EMAIL_TO": "alert@example.test",
                "ENABLE_AUTO_NOTION": "true",
                "ENABLE_EMAIL_ALERT": "true",
                "ATTACHMENT_SAVE_DIR": os.path.join(temp_dir, "attachments"),
                "LOG_DIR": os.path.join(temp_dir, "logs"),
            }
            with patch.dict(os.environ, values, clear=True):
                config = load_config(load_env=False)

        self.assertTrue(config.enable_auto_notion)
        self.assertTrue(config.enable_email_alert)
        self.assertEqual(config.notion_data_source_id, "fake-data-source")
        self.assertEqual(config.work_email_account, "work@example.test")

    def test_watch_interval_must_be_integer(self) -> None:
        with patch.dict(
            os.environ,
            {
                "WATCH_INTERVAL_SEC": "fast",
                "WORK_EMAIL_ACCOUNT": "work@example.test",
            },
            clear=True,
        ):
            with self.assertRaises(ConfigurationError):
                load_config(load_env=False)

    def test_work_email_account_is_required(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ConfigurationError) as context:
                load_config(load_env=False)
        self.assertIn("WORK_EMAIL_ACCOUNT", str(context.exception))


if __name__ == "__main__":
    unittest.main()
