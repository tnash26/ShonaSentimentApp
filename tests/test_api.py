"""HTTP API."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from api.limits import max_body_bytes
from api.log import LOGGER_NAME, JsonFormatter
from api.main import create_app
from api.settings import Settings

KEY = "test-key-one"
HEADERS = {"X-API-Key": KEY}


@pytest.fixture
def client() -> TestClient:
    settings = Settings(api_keys=frozenset({KEY, "test-key-two"}), max_text_chars=50)
    return TestClient(create_app(settings))


def test_healthz_needs_no_key(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version(client: TestClient) -> None:
    body = client.get("/version").json()
    assert body["model_version"] == "1.1.0"
    assert len(body["data_version"]) == 12


def test_analyze_with_a_valid_key(client: TestClient) -> None:
    response = client.post("/v1/analyze", json={"text": "Kurwadziwa zvikuru"}, headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert body["input"] == "Kurwadziwa zvikuru"
    assert body["sentiment"] == {"label": "negative", "score": -0.15, "method": "lexicon"}
    assert [match["text"] for match in body["matched_expressions"]] == ["kurwadziwa", "zvikuru"]
    assert body["coverage"] == 1.0


def test_second_configured_key_also_works(client: TestClient) -> None:
    response = client.post(
        "/v1/analyze", json={"text": "kufara"}, headers={"X-API-Key": "test-key-two"}
    )
    assert response.status_code == 200


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}])
def test_analyze_without_a_valid_key_is_refused(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.post("/v1/analyze", json={"text": "kufara"}, headers=headers)
    assert response.status_code == 401
    assert "kufara" not in response.text


def test_no_configured_keys_refuses_everything() -> None:
    client = TestClient(create_app(Settings()))
    assert client.post("/v1/analyze", json={"text": "kufara"}, headers=HEADERS).status_code == 401
    assert client.post("/v1/analyze", json={"text": "kufara"}).status_code == 401
    assert client.get("/healthz").status_code == 200


@pytest.mark.parametrize(
    "payload", [{"text": ""}, {"text": "   \n"}, {"text": "a" * 51}, {}, {"text": 5}]
)
def test_bad_input_is_rejected(client: TestClient, payload: dict[str, object]) -> None:
    response = client.post("/v1/analyze", json=payload, headers=HEADERS)
    assert response.status_code == 422


def test_text_at_the_length_limit_is_accepted(client: TestClient) -> None:
    response = client.post("/v1/analyze", json={"text": "a" * 50}, headers=HEADERS)
    assert response.status_code == 200


def test_request_id_is_returned_and_unsafe_ids_are_replaced(client: TestClient) -> None:
    kept = client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert kept.headers["X-Request-ID"] == "abc-123"
    replaced = client.get("/healthz", headers={"X-Request-ID": "bad id\twith spaces"})
    assert len(replaced.headers["X-Request-ID"]) == 32


def test_request_log_is_json_and_never_contains_the_text(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        client.post("/v1/analyze", json={"text": "kurwadziwa mutengi"}, headers=HEADERS)
    record = caplog.records[-1]
    line = json.loads(JsonFormatter().format(record))
    assert line["event"] == "request"
    assert line["path"] == "/v1/analyze"
    assert line["status"] == 200
    assert line["label"] == "negative"
    assert line["token_count"] == 2
    assert "duration_ms" in line
    assert "kurwadziwa" not in json.dumps(line)
    assert KEY not in json.dumps(line)


def test_docs_can_be_switched_off() -> None:
    on = TestClient(create_app(Settings(api_keys=frozenset({KEY}))))
    off = TestClient(create_app(Settings(api_keys=frozenset({KEY}), docs_enabled=False)))
    assert on.get("/docs").status_code == 200
    assert off.get("/docs").status_code == 404
    assert off.get("/openapi.json").status_code == 404


def test_settings_from_environment() -> None:
    settings = Settings.from_env(
        {
            "SHONA_API_KEYS": " one, two ,,",
            "SHONA_MAX_TEXT_CHARS": "120",
            "SHONA_DOCS_ENABLED": "false",
            "SHONA_LOG_LEVEL": "debug",
        }
    )
    assert settings == Settings(frozenset({"one", "two"}), 120, False, "DEBUG")
    assert Settings.from_env({}) == Settings()


def test_declared_oversized_body_is_refused_before_it_is_read(client: TestClient) -> None:
    body = b'{"text": "' + b"a" * max_body_bytes(50) + b'"}'
    # No key: the refusal must not depend on being authenticated.
    response = client.post(
        "/v1/analyze", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert "X-Request-ID" in response.headers


def test_chunked_oversized_body_is_stopped_while_streaming(client: TestClient) -> None:
    def chunks() -> Iterator[bytes]:
        yield b'{"text": "'
        for _ in range(max_body_bytes(50) // 100 + 1):
            yield b"a" * 100
        yield b'"}'

    response = client.post(
        "/v1/analyze",
        content=chunks(),
        headers={"Content-Type": "application/json", **HEADERS},
    )
    assert "content-length" not in response.request.headers
    assert response.status_code == 413


def test_invalid_content_length_is_refused(client: TestClient) -> None:
    response = client.post(
        "/v1/analyze",
        content=b"{}",
        headers={"Content-Type": "application/json", "Content-Length": "lots", **HEADERS},
    )
    assert response.status_code == 413


def test_body_limit_leaves_room_for_the_longest_allowed_text(client: TestClient) -> None:
    # 50 characters outside the basic plane, each escaped as a surrogate pair (12 bytes).
    body = json.dumps({"text": "\U0001f600" * 50}).encode("ascii")
    assert len(body) > 50 * 4
    response = client.post(
        "/v1/analyze", content=body, headers={"Content-Type": "application/json", **HEADERS}
    )
    assert response.status_code == 200
    assert max_body_bytes(5000) == 61024
