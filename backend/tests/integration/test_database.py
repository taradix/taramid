"""Integration tests for the database service."""

from subprocess import CalledProcessError

import pytest
from pytest_xdocker.docker import docker
from pytest_xdocker.retry import retry


def test_database_version(compose_env, database_service):
    """The database service should accept connections as POSTGRES_USER."""
    command = (
        docker.exec_(database_service.name)
        .with_env("PGPASSWORD", compose_env["POSTGRES_PASSWORD"])
        .with_command(
            "psql",
            f"--host={database_service.ip}",
            f"--username={compose_env['POSTGRES_USER']}",
            f"--dbname={compose_env['POSTGRES_DB']}",
            "--command=SELECT VERSION();",
        )
    )
    result = retry(command.execute).catching(CalledProcessError)
    assert "PostgreSQL" in result


def test_database_rejects_bad_credentials(compose_env, database_service):
    """The database service should reject connections with the wrong password."""
    command = (
        docker.exec_(database_service.name)
        .with_env("PGPASSWORD", "wrongpassword")
        .with_command(
            "psql",
            f"--host={database_service.ip}",
            f"--username={compose_env['POSTGRES_USER']}",
            f"--dbname={compose_env['POSTGRES_DB']}",
            "--command=SELECT 1;",
        )
    )
    with pytest.raises(CalledProcessError):
        command.execute()
