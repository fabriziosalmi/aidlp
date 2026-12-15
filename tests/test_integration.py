import logging
import pytest
from unittest.mock import AsyncMock
from mitmproxy.test import tflow
from src.proxy_core import DLPAddon


class _Options:
    def __init__(self, ssl_insecure):
        self.ssl_insecure = ssl_insecure


def test_warns_when_upstream_verification_is_disabled(caplog):
    """Running without upstream verification must never be silent.

    mitmdump can be driven directly, bypassing the CLI's own warning, so
    the addon checks the option it actually runs with.
    """
    with caplog.at_level(logging.WARNING, logger="dlp_proxy"):
        assert DLPAddon.warn_if_upstream_unverified(_Options(True)) is True
    assert "verification is DISABLED" in caplog.text


def test_no_warning_when_upstream_verification_is_enabled():
    assert DLPAddon.warn_if_upstream_unverified(_Options(False)) is False
    assert DLPAddon.warn_if_upstream_unverified(None) is False


def _flow(content=b"test", content_type="text/plain", path=None):
    f = tflow.tflow()
    f.request.method = "POST"
    f.request.headers["Content-Type"] = content_type
    f.request.content = content
    if path is not None:
        f.request.path = path
    return f


def _stub_redact(returns="[REDACTED]"):
    return AsyncMock(
        return_value=(
            returns,
            {"static_replacements": 1, "ml_replacements": 0, "pii_types": {}},
        )
    )


@pytest.mark.asyncio
async def test_dlp_addon_redaction_fail_closed():
    addon = DLPAddon()
    # Mock DLP Engine to fail
    addon.dlp_engine.redact = AsyncMock(side_effect=Exception("DLP Crash"))

    f = _flow()
    await addon.request(f)

    # Verify 500 response (Fail Closed)
    assert f.response is not None
    assert f.response.status_code == 500
    assert b"DLP Policy Violation" in f.response.content
    addon.dlp_engine.shutdown()


@pytest.mark.asyncio
async def test_dlp_addon_redaction_success():
    addon = DLPAddon()
    # Mock DLP Engine to return redacted content
    addon.dlp_engine.redact = AsyncMock(return_value=("redacted", {}))

    f = _flow(content=b"sensitive")
    await addon.request(f)

    assert f.request.text == "redacted"
    addon.dlp_engine.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content_type",
    ["application/octet-stream", "application/x-www-form-urlencoded", ""],
)
async def test_unrecognised_content_type_is_still_inspected(content_type):
    """Regression: the old allow-list skipped anything that was not JSON or
    text/*, so setting Content-Type: application/octet-stream bypassed DLP
    entirely.
    """
    addon = DLPAddon()
    addon.dlp_engine.redact = _stub_redact()

    f = _flow(content=b"my api_key is hunter2", content_type=content_type)
    await addon.request(f)

    addon.dlp_engine.redact.assert_awaited()
    assert f.request.text == "[REDACTED]"
    addon.dlp_engine.shutdown()


@pytest.mark.asyncio
async def test_binary_content_type_is_skipped():
    addon = DLPAddon()
    addon.dlp_engine.redact = _stub_redact()

    f = _flow(content=b"\x89PNG\r\n\x1a\n", content_type="image/png")
    await addon.request(f)

    addon.dlp_engine.redact.assert_not_called()
    addon.dlp_engine.shutdown()


@pytest.mark.asyncio
async def test_query_string_is_redacted():
    """Regression: only bodies were scanned, so a secret in the query string
    was forwarded untouched.
    """
    addon = DLPAddon()
    addon.dlp_engine.redact = _stub_redact()

    f = tflow.tflow()
    f.request.method = "GET"
    f.request.content = b""
    f.request.path = "/v1/completions?prompt=my-api_key"

    await addon.request(f)

    assert f.request.query["prompt"] == "[REDACTED]"
    addon.dlp_engine.shutdown()


def _encoded_flow(raw: bytes, content_encoding: str):
    """A flow whose body bytes do not match its declared Content-Encoding.

    raw_content bypasses the encoder, so the bytes on the wire are exactly
    `raw` while the header still promises `content_encoding`.
    """
    f = tflow.tflow()
    f.request.method = "POST"
    f.request.headers["Content-Type"] = "text/plain"
    f.request.headers["Content-Encoding"] = content_encoding
    f.request.raw_content = raw
    return f


@pytest.mark.asyncio
@pytest.mark.parametrize("content_encoding", ["gzip", "deflate", "x-unknown"])
async def test_undecodable_body_fails_closed(content_encoding):
    """A body that cannot be decoded must be blocked, never forwarded.

    Reading flow.request.content raised ValueError outside the fail-closed
    path, mitmproxy logged an addon error and relayed the request as it was,
    so the plaintext secret behind a bogus Content-Encoding reached upstream.
    """
    addon = DLPAddon(dlp_engine=AsyncMock())
    addon.dlp_engine.redact = _stub_redact()

    f = _encoded_flow(b"my key is supersecret", content_encoding)
    await addon.request(f)

    assert f.response is not None
    assert f.response.status_code == 500
    assert b"dlp_blocked" in f.response.content


@pytest.mark.asyncio
async def test_valid_gzip_body_is_still_inspected():
    """The fail-closed guard must not block bodies mitmproxy can decode."""
    import gzip

    addon = DLPAddon(dlp_engine=AsyncMock())
    addon.dlp_engine.redact = _stub_redact()

    f = _encoded_flow(gzip.compress(b"my key is supersecret"), "gzip")
    await addon.request(f)

    assert f.response is None
    assert f.request.content == b"[REDACTED]"
    addon.dlp_engine.redact.assert_awaited()


def _passthrough_engine(secret="supersecret"):
    """An engine stub that redacts only `secret`, like a one-term FlashText."""
    engine = AsyncMock()

    async def redact(text, request_id="unknown"):
        hits = text.count(secret)
        return text.replace(secret, "[REDACTED]"), {
            "static_replacements": hits,
            "ml_replacements": 0,
            "pii_types": {},
        }

    engine.redact = redact
    return engine


@pytest.mark.asyncio
async def test_json_without_findings_is_forwarded_byte_for_byte_and_not_counted():
    """Re-serialising the parsed JSON never reproduced the original bytes.

    The changed check compared the re-serialised body with the original
    text, so every JSON request -- compact separators, key order, escapes --
    counted as redacted and was rewritten even when nothing was found.
    """
    from src.proxy_core import REDACTED_TOTAL

    addon = DLPAddon(dlp_engine=_passthrough_engine())
    original = b'{"model":"gpt-x","messages":[{"role":"user","content":"caf\\u00e9"}]}'
    f = _flow(content=original, content_type="application/json")

    before = REDACTED_TOTAL._value.get()
    await addon.request(f)

    assert f.response is None
    assert f.request.content == original
    assert REDACTED_TOTAL._value.get() == before


@pytest.mark.asyncio
async def test_json_with_a_finding_is_rewritten_and_counted():
    import json

    from src.proxy_core import REDACTED_TOTAL

    addon = DLPAddon(dlp_engine=_passthrough_engine())
    original = b'{"model":"gpt-x","messages":[{"role":"user","content":"key supersecret"}]}'
    f = _flow(content=original, content_type="application/json")

    before = REDACTED_TOTAL._value.get()
    await addon.request(f)

    assert f.response is None
    assert json.loads(f.request.content) == {
        "model": "gpt-x",
        "messages": [{"role": "user", "content": "key [REDACTED]"}],
    }
    assert REDACTED_TOTAL._value.get() == before + 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content_type",
    ["image/png", "application/pdf", "font/woff2", "application/zip", "image/svg+xml"],
)
async def test_text_declared_as_binary_is_inspected(content_type):
    """The declared Content-Type alone used to decide that a body was binary.

    It is set by the client, so `Content-Type: image/png` on a plain-text
    prompt skipped inspection and the secret reached the upstream.
    """
    addon = DLPAddon(dlp_engine=AsyncMock())
    addon.dlp_engine.redact = _stub_redact()

    f = _flow(content=b"my api_key is hunter2", content_type=content_type)
    await addon.request(f)

    addon.dlp_engine.redact.assert_awaited()
    assert f.request.content == b"[REDACTED]"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content_type,body",
    [
        ("image/png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR password"),
        ("image/jpeg", b"\xff\xd8\xff\xe0\x00\x10JFIF\x00 password"),
        ("application/gzip", b"\x1f\x8b\x08\x00\x00\x00\x00\x00 password"),
        ("application/pdf", b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n password"),
    ],
)
async def test_genuine_binary_bodies_are_forwarded_untouched(content_type, body):
    """Real binary formats are not valid UTF-8 and must not be rewritten."""
    addon = DLPAddon(dlp_engine=AsyncMock())
    addon.dlp_engine.redact = _stub_redact()

    f = _flow(content=body, content_type=content_type)
    await addon.request(f)

    addon.dlp_engine.redact.assert_not_called()
    assert f.request.content == body
