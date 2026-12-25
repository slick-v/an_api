import os
import time

import fakeredis
import pytest
from redis import Redis

from app import rate_limit

EMAIL = "a@example.com"
PASSWORD = "password123"


@pytest.fixture(autouse=True)
def redis(monkeypatch):
    """A fake Redis on your PC, a real one in GitHub Actions. Emptied before every test."""
    url = os.getenv("TEST_REDIS_URL")
    client = Redis.from_url(url) if url else fakeredis.FakeRedis()
    client.flushdb()
    monkeypatch.setattr(rate_limit, "redis_client", client)
    return client


def login(client, password, email=EMAIL):
    return client.post("/login", data={"username": email, "password": password})


@pytest.fixture(autouse=True)
def user(client):
    client.post("/register", json={"email": EMAIL, "password": PASSWORD})


def test_sixth_try_is_blocked_even_with_the_right_password(client):
    for _ in range(5):
        assert login(client, "wrong").status_code == 401
    res = login(client, PASSWORD)
    assert res.status_code == 429
    assert 0 < int(res.headers["Retry-After"]) <= 300


def test_changing_capital_letters_does_not_avoid_the_limit(client):
    for _ in range(5):
        login(client, "wrong")
    assert login(client, "wrong", email="A@Example.com").status_code == 429


def test_one_user_being_blocked_does_not_block_others(client):
    for _ in range(6):
        login(client, "wrong")
    assert login(client, "wrong", email="b@example.com").status_code == 401


def test_correct_login_resets_the_count(client):
    for _ in range(4):
        login(client, "wrong")
    assert login(client, PASSWORD).status_code == 200
    for _ in range(5):
        assert login(client, "wrong").status_code == 401


def test_block_ends_when_the_counter_expires(client, redis):
    for _ in range(6):
        login(client, "wrong")
    key = redis.keys("login:*")[0]
    assert 0 < redis.ttl(key) <= 300  # it will expire by itself
    redis.delete(key)  # pretend the 5 minutes have passed
    assert login(client, PASSWORD).status_code == 200


def test_login_still_works_when_redis_is_down(client, monkeypatch):
    monkeypatch.setattr(rate_limit, "redis_client", rate_limit.connect("redis://127.0.0.1:1"))
    start = time.perf_counter()
    assert login(client, PASSWORD).status_code == 200
    assert time.perf_counter() - start < 5  # and it doesn't hang