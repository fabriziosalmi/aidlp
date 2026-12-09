import pytest

from unittest.mock import patch
from src.dlp_engine import TermFetchError, VaultTermProvider


def _provider():
    return VaultTermProvider(
        url="http://localhost:8200", token="token", path="secret/data"
    )


def test_vault_provider_success():
    # Mock hvac client
    with patch("src.dlp_engine.hvac.Client") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_client_instance.is_authenticated.return_value = True

        # Mock read_secret_version response
        mock_client_instance.secrets.kv.v2.read_secret_version.return_value = {
            "data": {"data": {"term1": "secret1", "term2": ["secret2", "secret3"]}}
        }

        terms = _provider().get_terms()

        assert "secret1" in terms
        assert "secret2" in terms
        assert "secret3" in terms
        assert len(terms) == 3


def test_vault_provider_unauthenticated_raises():
    """A failed fetch must NOT be reported as 'no terms'.

    Returning [] here would install an empty keyword set upstream and
    silently forward secrets in the clear.
    """
    with patch("src.dlp_engine.hvac.Client") as MockClient:
        MockClient.return_value.is_authenticated.return_value = False

        with pytest.raises(TermFetchError):
            _provider().get_terms()


def test_vault_provider_exception_raises():
    with patch("src.dlp_engine.hvac.Client") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_client_instance.is_authenticated.return_value = True
        mock_client_instance.secrets.kv.v2.read_secret_version.side_effect = Exception(
            "Vault error"
        )

        with pytest.raises(TermFetchError):
            _provider().get_terms()


def test_vault_provider_serves_cache_after_outage():
    """Once a good fetch happened, a later outage falls back to it."""
    with patch("src.dlp_engine.hvac.Client") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_client_instance.is_authenticated.return_value = True
        read = mock_client_instance.secrets.kv.v2.read_secret_version
        read.return_value = {"data": {"data": {"term1": "secret1"}}}

        provider = _provider()
        assert provider.get_terms() == ["secret1"]

        # Vault goes away; the provider must keep serving the last good list
        # instead of emptying the term set.
        read.side_effect = Exception("Vault unreachable")
        assert provider.get_terms() == ["secret1"]
        assert provider.last_fetch_failed is True


def test_vault_breaker_state_metric_and_reload_failure_tracking():
    """Issue #53: breaker state is exported and cached fallbacks count as failures."""
    from src.config import DLPConfig, SecretsProviderConfig, VaultConfig
    from src.dlp_engine import (
        DLPEngine,
        TERM_RELOAD_FAILURES,
        TERMS_LAST_RELOAD,
        VAULT_BREAKER_STATE,
    )

    with patch("src.dlp_engine.hvac.Client") as MockClient:
        mock_client = MockClient.return_value
        mock_client.is_authenticated.return_value = True
        read = mock_client.secrets.kv.v2.read_secret_version
        read.return_value = {"data": {"data": {"term1": "secret1"}}}

        cfg = DLPConfig(
            ml_enabled=False,
            secrets_provider=SecretsProviderConfig(
                type="vault",
                vault=VaultConfig(url="http://vault:8200", token="tok", path="aidlp/terms"),
            ),
        )
        engine = DLPEngine(dlp_config=cfg)
        assert VAULT_BREAKER_STATE._value.get() == 0.0  # closed
        ts_after_good_load = TERMS_LAST_RELOAD._value.get()
        failures_before = TERM_RELOAD_FAILURES.labels(source="vault")._value.get()

        # Simulate Vault outage long enough to open the breaker (fail_max=3).
        read.side_effect = Exception("Vault unreachable")
        for _ in range(3):
            assert engine.reload_config(force=True) is False

        assert VAULT_BREAKER_STATE._value.get() == 2.0  # open
        assert (
            TERM_RELOAD_FAILURES.labels(source="vault")._value.get()
            == failures_before + 3
        )
        assert TERMS_LAST_RELOAD._value.get() == ts_after_good_load
