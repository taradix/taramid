"""Integration tests for the database-exporter service."""

import urllib.error
import urllib.request

from pytest_xdocker.retry import retry


def test_database_exporter_metrics(database_exporter_service):
    """The database-exporter service should reach the database."""

    def get_metrics():
        with urllib.request.urlopen(f"http://{database_exporter_service.ip}:9187/metrics", timeout=5) as resp:
            metrics = resp.read().decode()
        assert "\npg_up 1" in metrics
        return metrics

    retry(get_metrics).catching((urllib.error.URLError, AssertionError))
