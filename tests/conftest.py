"""Fixtures partilhadas entre testes de integração e testes HTTP."""

from __future__ import annotations

import os

import pytest
import requests
from fastapi.testclient import TestClient


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--api-base-url",
        action="store",
        default=None,
        metavar="URL",
        help=(
            "URL base da API a testar (ex.: http://127.0.0.1:9000 ou https://aluno.onrender.com). "
            "Substitui API_BASE_URL no ambiente para os testes HTTP."
        ),
    )


def _origem_responde(url_base: str) -> bool:
    """Confirma que há um servidor HTTP (FastAPI, Flask, etc.), sem depender de /openapi.json."""
    for suffix in ("", "/", "/openapi.json", "/docs"):
        try:
            r = requests.get(f"{url_base}{suffix}", timeout=5)
            if r.status_code < 500:
                return True
        except requests.RequestException:
            continue
    return False


@pytest.fixture
def estado_limpo_integracao():
    """Garante armazenamento em memória limpo entre testes de integração."""
    from main import reset_demo_state

    reset_demo_state()
    yield
    reset_demo_state()


@pytest.fixture
def cliente_integracao(estado_limpo_integracao):
    """TestClient (Starlette/FastAPI): chama a app na mesma memória, sem servidor TCP."""
    from main import app

    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="session")
def url_base_api_http(request: pytest.FixtureRequest) -> str:
    opt = request.config.getoption("--api-base-url")
    if opt:
        return str(opt).rstrip("/")
    return os.environ.get("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


@pytest.fixture(scope="session")
def servidor_http_disponivel(url_base_api_http: str) -> str:
    """Se não houver servidor, os testes *Http* são ignorados com mensagem clara."""
    if not _origem_responde(url_base_api_http):
        pytest.skip(
            f"Sem resposta útil em {url_base_api_http}. "
            "Confirma que a API do aluno está a correr e que a URL está correta."
        )
    return url_base_api_http
