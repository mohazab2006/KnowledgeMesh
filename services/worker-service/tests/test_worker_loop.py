import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from app.worker import loop


class FakeRedis:
    """Replays scripted brpop outcomes, then cancels the loop like a shutdown."""

    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = list(outcomes)
        self.closed = False

    async def brpop(self, _queue: str, timeout: int) -> tuple[str, str] | None:
        if not self._outcomes:
            raise asyncio.CancelledError
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    async def aclose(self) -> None:
        self.closed = True


def _job(document_id: str) -> tuple[str, str]:
    return ("km:ingestion:jobs", json.dumps({"document_id": document_id}))


@pytest.fixture
def processed(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    handler = AsyncMock()
    monkeypatch.setattr(loop, "process_ingestion_job", handler)
    monkeypatch.setattr(loop.asyncio, "sleep", AsyncMock())
    return handler


def test_timeout_on_idle_queue_does_not_stop_worker(processed: AsyncMock) -> None:
    client = FakeRedis([RedisTimeoutError("idle"), None, _job("doc-1")])

    asyncio.run(loop.worker_loop(client))

    processed.assert_awaited_once_with({"document_id": "doc-1"})
    assert client.closed


def test_lost_connection_backs_off_and_recovers(processed: AsyncMock) -> None:
    client = FakeRedis([RedisConnectionError("down"), _job("doc-2")])

    asyncio.run(loop.worker_loop(client))

    loop.asyncio.sleep.assert_awaited_once_with(loop.RECONNECT_DELAY_SECONDS)
    processed.assert_awaited_once_with({"document_id": "doc-2"})


def test_failing_job_does_not_stop_worker(processed: AsyncMock) -> None:
    processed.side_effect = [RuntimeError("boom"), None]
    client = FakeRedis([_job("bad"), ("km:ingestion:jobs", "not json"), _job("ok")])

    asyncio.run(loop.worker_loop(client))

    assert [c.args[0] for c in processed.await_args_list] == [
        {"document_id": "bad"},
        {"document_id": "ok"},
    ]
