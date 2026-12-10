from collections.abc import Iterator

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from register_exception_handlers import register_exception_handlers

from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)


def _build_client() -> Iterator[TestClient]:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/overlap")
    async def overlap() -> None:
        raise BusinessRuleException("APPOINTMENT_OVERLAP", "detalle")

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundException("APPOINTMENT_NOT_FOUND")

    @app.get("/unauthorized")
    async def unauthorized() -> None:
        raise HTTPException(
            status_code=401,
            detail="Falta token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.get("/forbidden")
    async def forbidden() -> None:
        raise HTTPException(status_code=403, detail="Sin permisos")

    @app.get("/teapot")
    async def teapot() -> None:
        raise HTTPException(status_code=418, detail="Soy una tetera")

    with TestClient(app) as client:
        yield client


@pytest.fixture()
def client() -> Iterator[TestClient]:
    yield from _build_client()


def test_business_rule_exposes_code_and_reason(client: TestClient) -> None:
    response = client.get("/overlap")

    assert response.status_code == 400
    assert response.json() == {
        "detail": "APPOINTMENT_OVERLAP: detalle",
        "code": "APPOINTMENT_OVERLAP",
        "reason": "detalle",
    }


def test_not_found_without_reason(client: TestClient) -> None:
    response = client.get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "APPOINTMENT_NOT_FOUND",
        "code": "APPOINTMENT_NOT_FOUND",
        "reason": None,
    }


def test_http_exception_401(client: TestClient) -> None:
    response = client.get("/unauthorized")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Falta token",
        "code": "UNAUTHORIZED",
        "reason": "Falta token",
    }
    assert response.headers["www-authenticate"] == "Bearer"


def test_http_exception_403(client: TestClient) -> None:
    response = client.get("/forbidden")

    assert response.status_code == 403
    assert response.json() == {
        "detail": "Sin permisos",
        "code": "FORBIDDEN",
        "reason": "Sin permisos",
    }


def test_http_exception_other_status(client: TestClient) -> None:
    response = client.get("/teapot")

    assert response.status_code == 418
    assert response.json() == {
        "detail": "Soy una tetera",
        "code": "HTTP_ERROR",
        "reason": "Soy una tetera",
    }
