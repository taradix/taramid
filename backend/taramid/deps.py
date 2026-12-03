"""FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends
from keycloak import KeycloakAdmin, KeycloakOpenID
from sqlalchemy.orm import Session as DBSession

from taramid.db import get_db_session
from taramid.keycloak import get_keycloak_admin, get_keycloak_openid


async def get_db():
    with get_db_session() as db:
        yield db

DbDep = Annotated[DBSession, Depends(get_db)]
KeycloakAdminDep = Annotated[KeycloakAdmin, Depends(get_keycloak_admin)]
KeycloakOpenIDDep = Annotated[KeycloakOpenID, Depends(get_keycloak_openid)]
