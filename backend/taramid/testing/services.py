"""Service fixtures."""

import os
from functools import partial

import pytest
from httpx import Client
from pytest_xdocker.compose import ComposeServer, PullPolicy
from pytest_xdocker.docker import docker


@pytest.fixture(scope="session")
def env_vars(compose_project_name):
    """Environment variables for the services.

    Static because they are persisted in volumes, e.g. keycloak-database-data.
    """
    return {
        "COMPOSE_PROJECT_NAME": compose_project_name,
        "BORG_PASSPHRASE": "test",
        "SERVER_HOSTNAME": "test.local",
        "KEYCLOAK_DB_NAME": "keycloak",
        "KEYCLOAK_DB_USER": "keycloak",
        "KEYCLOAK_DB_PASSWORD": "test",
        "POSTGRES_DB": "test",
        "POSTGRES_USER": "test",
        "POSTGRES_PASSWORD": "test",
        "DATABASE_URL": "postgresql+psycopg://test:test@taramid-database:5432/test",
        "KEYCLOAK_ADMIN": "admin",
        "KEYCLOAK_ADMIN_PASSWORD": "test",
        "KEYCLOAK_URL": "http://taramid-keycloak:8080/auth",
        "KEYCLOAK_REALM": "taram",
        "KEYCLOAK_CLIENT_ID": "taramid",
        "KEYCLOAK_CLIENT_SECRET": "test",
        "SMTP_HOST": "smtp.test.local",
        "SMTP_USERNAME": "noreply@test.local",
        "SMTP_PASSWORD": "test",
        "GRAFANA_URL": "https://grafana.test.local/grafana",
        "GRAFANA_CLIENT_SECRET": "test",
        "PORTAL_URL": "https://portal.test.local",
        "MAIL_URL": "https://mail.test.local",
        "MAIL_CLIENT_SECRET": "test",
        "LISTS_URL": "https://lists.test.local",
        "LISTS_CLIENT_SECRET": "test",
        "WIKI_URL": "https://wiki.test.local",
        "WIKI_CLIENT_SECRET": "test",
        "CERT_SELF_SIGNED": "1",
        "CERT_RELOAD_INTERVAL": "1",
    }


@pytest.fixture(scope="session")
def env_file(env_vars, request):
    """Environment file containing `env_vars`.

    Cached for troubleshooting purposes.
    """
    env_file = request.config.cache.makedir("taramid") / "env"
    with env_file.open("w") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")

    return env_file


@pytest.fixture(scope="session")
def compose_server(env_file, process, request):
    """Compose server built from source, or for the prebuilt images tagged IMAGE_TAG."""
    image_tag = os.environ.get("IMAGE_TAG")
    return partial(
        ComposeServer,
        env_file=env_file,
        compose_files=[request.config.rootpath.parent / "compose.yml"],
        build=not image_tag,
        pull=PullPolicy.MISSING if image_tag else None,
        process=process,
    )


@pytest.fixture(scope="session")
def borgmatic_service(compose_server, database_service):
    """Borgmatic service fixture, backing up to the borgmatic-repository volume."""
    server = compose_server("crond: crond")
    with server.run("borgmatic") as service:
        # Like its cron command, since nothing here starts borgmatic-init.
        docker.exec_(service.name).with_command("borgmatic", "repo-create", "--encryption", "repokey-blake2").execute()
        yield service


@pytest.fixture(scope="session")
def database_service(compose_server):
    """Database service fixture."""
    server = compose_server("database system is ready to accept connections")
    with server.run("database") as service:
        yield service


@pytest.fixture(scope="session")
def database_exporter_service(compose_server):
    """Database-exporter service fixture."""
    server = compose_server("Listening on")
    with server.run("database-exporter") as service:
        yield service


@pytest.fixture(scope="session")
def certbot_service(compose_server):
    """Certbot service fixture, with a self-signed dev cert."""
    server = compose_server("Ready")
    with server.run("certbot") as service:
        yield service


@pytest.fixture(scope="session")
def nginx_service(compose_server):
    """Nginx service fixture."""
    server = compose_server("start worker process")
    with server.run("nginx") as service:
        yield service


@pytest.fixture(scope="session")
def keycloak_service(compose_server, nginx_service):
    """Keycloak service fixture, once nginx is up and keycloak-config has applied the realm."""
    server = compose_server("started in")
    with server.run("keycloak") as service:
        yield service


@pytest.fixture
def nginx_client(nginx_service):
    """Client to the nginx service fixture, over the self-signed dev cert."""
    url = f"https://{nginx_service.ip}"
    with Client(base_url=url, timeout=5.0, verify=False) as client:  # noqa: S501
        yield client
