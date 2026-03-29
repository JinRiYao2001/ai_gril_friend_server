"""验证配置加载和 URL 拼接"""
from app.config import settings


def test_database_url_contains_host():
    assert settings.postgres_host in settings.database_url


def test_redis_url_format():
    assert settings.redis_url.startswith("redis://")


def test_dev_user_id_not_empty():
    assert settings.dev_user_id != ""
