"""Constantes e helpers partilhados pelos testes."""

from __future__ import annotations

LOGIN_EMAIL_VALIDO = "usuario@esoft.com"
LOGIN_PASSWORD_VALIDO = "Abc123"


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def payload_jogo_exemplo() -> dict:
    """Alinhado com APIs que exigem tipo, nota e review no corpo (ex.: projeto Railway típico)."""
    return {
        "nome": "The Witcher 3",
        "genero": "RPG",
        "ano": 2015,
        "tipo": "RPG de mundo aberto",
        "nota": 9,
        "review": "Excelente narrativa e exploração.",
    }


def payload_jogo_atualizado() -> dict:
    return {
        "nome": "The Witcher 3: Wild Hunt",
        "genero": "RPG/Ação",
        "ano": 2015,
        "tipo": "RPG / ação",
        "nota": 10,
        "review": "Versão expandida; ainda referência no género.",
    }
