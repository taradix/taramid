"""Integration tests for the borgmatic service."""

from subprocess import PIPE, STDOUT

import pytest
from pytest_xdocker.docker import docker


def borgmatic(service, *args):
    """Run borgmatic in the service."""
    return docker.exec_(service.name).with_command("borgmatic", *args).execute()


def psql(service, compose_env, sql):
    """Run SQL on the taramid database from the service, as the server's superuser."""
    return (
        docker.exec_(service.name)
        .with_env("PGPASSWORD", compose_env["KEYCLOAK_DB_PASSWORD"])
        .with_command(
            "psql",
            "--host=taramid-database",
            f"--username={compose_env['KEYCLOAK_DB_USER']}",
            f"--dbname={compose_env['POSTGRES_DB']}",
            "--tuples-only",
            "--no-align",
            "--set=ON_ERROR_STOP=1",
            f"--command={sql}",
        )
        .execute()
    )


def test_borgmatic_restore_database(borgmatic_service, compose_env):
    """Restoring the latest archive should bring back a deleted row."""
    psql(
        borgmatic_service,
        compose_env,
        "DROP TABLE IF EXISTS borgmatic_test; CREATE TABLE borgmatic_test AS SELECT md5(random()::text) AS value",
    )
    value = psql(borgmatic_service, compose_env, "SELECT value FROM borgmatic_test").strip()
    borgmatic(borgmatic_service, "create")
    psql(borgmatic_service, compose_env, "DELETE FROM borgmatic_test")

    borgmatic(borgmatic_service, "restore", "--archive", "latest")

    assert psql(borgmatic_service, compose_env, "SELECT value FROM borgmatic_test").strip() == value


@pytest.fixture(scope="module")
def archived_paths(borgmatic_service):
    """Paths in a new archive."""
    borgmatic(borgmatic_service, "create")
    return borgmatic(borgmatic_service, "list", "--archive", "latest", "--format", "{path}{NL}").splitlines()


@pytest.mark.parametrize("database", ["keycloak", "test"])
def test_borgmatic_archives_database(archived_paths, database):
    """The latest archive should contain the dump of each database."""
    assert any(p.endswith(f"/postgresql_databases/taramid-database/{database}") for p in archived_paths)


def test_borgmatic_finds_latest_archive_from_a_new_container(archived_paths, compose_server):
    """A new container, like after a deploy, should find the archives of the previous one."""
    result = (
        compose_server("crond: crond")
        .compose(docker)
        .run("borgmatic")
        .with_remove()
        .with_command("borgmatic", "list", "--archive", "latest", "--format", "{path}{NL}")
        .execute(stdout=PIPE, stderr=STDOUT, text=True)
    )

    assert any(p.endswith("/postgresql_databases/taramid-database/keycloak") for p in result.stdout.splitlines())
