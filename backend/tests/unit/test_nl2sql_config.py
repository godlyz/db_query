"""Test OpenAI API configuration."""

import pytest
from app.config import settings
from app.services.nl2sql import NaturalLanguageToSQLService


def test_openai_config_loaded():
    """Test that OpenAI configuration is loaded."""
    assert settings.openai_api_key is not None
    assert settings.openai_api_base is not None
    assert settings.openai_api_base.startswith("https://")
    assert settings.openai_model is not None


def test_nl2sql_service_initialization():
    """Test NL2SQL service uses configured base URL and model."""
    service = NaturalLanguageToSQLService()
    # OpenAI SDK 自动在 URL 末尾添加斜杠
    assert str(service.client.base_url) == settings.openai_api_base or \
           str(service.client.base_url) == settings.openai_api_base + "/"
    # 验证使用的模型名称
    assert service.model == settings.openai_model


def test_custom_base_url(monkeypatch):
    """Test that custom base URL can be set via environment variable."""
    # 临时设置环境变量
    monkeypatch.setenv("OPENAI_API_BASE", "https://custom.api/v1")

    # 重新加载配置
    from app.config import Settings
    custom_settings = Settings()

    assert custom_settings.openai_api_base == "https://custom.api/v1"


def test_custom_model_name(monkeypatch):
    """Test that custom model name can be set via environment variable."""
    # 临时设置环境变量
    monkeypatch.setenv("OPENAI_MODEL", "deepseek-chat")

    # 重新加载配置
    from app.config import Settings
    custom_settings = Settings()

    assert custom_settings.openai_model == "deepseek-chat"
