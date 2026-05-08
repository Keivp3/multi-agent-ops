"""Configuration management for the multi-agent ops system."""

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic_settings import BaseSettings


class LLMConfig:
    provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    openai_base_url: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4096


class DatabaseConfig:
    url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/multi_agent_ops"
    echo: bool = False


class RedisConfig:
    url: str = "redis://localhost:6379/0"


class AppConfig(BaseSettings):
    app_name: str = "multi-agent-ops"
    debug: bool = True
    secret_key: str = "change-this-in-production"
    server_host: str = "0.0.0.0"
    server_port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    database: DatabaseConfig = DatabaseConfig()
    redis: RedisConfig = RedisConfig()
    llm: LLMConfig = LLMConfig()

    report_dir: str = "./data/reports"
    log_dir: str = "./data/logs"
    chroma_path: str = "./data/chroma"

    scheduler_timezone: str = "Asia/Shanghai"

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "AppConfig":
        config = cls()

        if config_path is None:
            config_path = os.getenv("CONFIG_PATH", "")
            if not config_path:
                # Try default locations
                for path in ["./config/default.yaml", "../config/default.yaml"]:
                    if Path(path).exists():
                        config_path = path
                        break

        if config_path and Path(config_path).exists():
            with open(config_path) as f:
                data = yaml.safe_load(f)
                if data:
                    config._apply_yaml(data)

        # Override with env vars
        config._apply_env()

        return config

    def _apply_yaml(self, data: dict) -> None:
        if "app" in data:
            self.app_name = data["app"].get("name", self.app_name)
            self.debug = data["app"].get("debug", self.debug)
            self.secret_key = data["app"].get("secret_key", self.secret_key)

        if "server" in data:
            self.server_host = data["server"].get("host", self.server_host)
            self.server_port = data["server"].get("port", self.server_port)
            self.cors_origins = data["server"].get("cors_origins", self.cors_origins)

        if "database" in data:
            self.database.url = data["database"].get("url", self.database.url)
            self.database.echo = data["database"].get("echo", self.database.echo)

        if "redis" in data:
            self.redis.url = data["redis"].get("url", self.redis.url)

        if "llm" in data:
            llm_data = data["llm"]
            self.llm.provider = llm_data.get("provider", self.llm.provider)
            if "ollama" in llm_data:
                self.llm.ollama_base_url = llm_data["ollama"].get("base_url", self.llm.ollama_base_url)
                self.llm.ollama_model = llm_data["ollama"].get("model", self.llm.ollama_model)
            if "openai" in llm_data:
                self.llm.openai_base_url = llm_data["openai"].get("base_url", self.llm.openai_base_url)
                self.llm.openai_api_key = llm_data["openai"].get("api_key", self.llm.openai_api_key)
                self.llm.openai_model = llm_data["openai"].get("model", self.llm.openai_model)

        if "storage" in data:
            self.report_dir = data["storage"].get("report_dir", self.report_dir)
            self.log_dir = data["storage"].get("log_dir", self.log_dir)

        if "scheduler" in data:
            self.scheduler_timezone = data["scheduler"].get("default_timezone", self.scheduler_timezone)

    def _apply_env(self) -> None:
        env_map = {
            "DATABASE_URL": ("database", "url"),
            "REDIS_URL": ("redis", "url"),
            "OLLAMA_BASE_URL": ("llm", "ollama_base_url"),
            "OLLAMA_MODEL": ("llm", "ollama_model"),
            "OPENAI_BASE_URL": ("llm", "openai_base_url"),
            "OPENAI_API_KEY": ("llm", "openai_api_key"),
            "OPENAI_MODEL": ("llm", "openai_model"),
            "LLM_PROVIDER": ("llm", "provider"),
            "DEBUG": ("debug",),
            "SECRET_KEY": ("secret_key",),
        }
        for env_key, attrs in env_map.items():
            value = os.getenv(env_key)
            if value is not None:
                obj = self
                for attr in attrs[:-1]:
                    obj = getattr(obj, attr)
                setattr(obj, attrs[-1], value)


settings = AppConfig.load()
