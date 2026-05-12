"""
API mínima de biblioteca de jogos (CRUD) + login, para suportar os testes automatizados.
Em produção, substitui este módulo pela tua aplicação real e mantém o mesmo contrato de rotas.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="Biblioteca de Jogos", version="1.0.0")

# Credenciais de demonstração (alinhadas com os testes)
DEMO_EMAIL = "usuario@esoft.com"
DEMO_PASSWORD = "Abc123"

# token -> email (sessão em memória)
_sessions: dict[str, str] = {}
# id (int) -> jogo
_games: dict[int, dict] = {}
_next_id: int = 1


def reset_demo_state() -> None:
    """Reinicia sessões e jogos em memória (uso típico: testes de integração)."""
    global _next_id
    _sessions.clear()
    _games.clear()
    _next_id = 1


class LoginBody(BaseModel):
    email: str
    password: str


class JogoCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    genero: str = Field(default="Ação", max_length=100)
    ano: int = Field(ge=1970, le=2100)
    tipo: str = Field(min_length=1, max_length=200)
    nota: int = Field(ge=0, le=10)
    review: str = Field(min_length=1, max_length=2000)


class JogoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=200)
    genero: str | None = Field(default=None, max_length=100)
    ano: int | None = Field(default=None, ge=1970, le=2100)
    tipo: str | None = Field(default=None, min_length=1, max_length=200)
    nota: int | None = Field(default=None, ge=0, le=10)
    review: str | None = Field(default=None, min_length=1, max_length=2000)


def _bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token em falta ou inválido",
        )
    token = authorization.split(" ", 1)[1].strip()
    if token not in _sessions:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
        )
    return token


@app.post("/login", status_code=status.HTTP_200_OK)
def login(body: LoginBody) -> dict:
    if body.email != DEMO_EMAIL or body.password != DEMO_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou password incorretos",
        )
    token = str(uuid.uuid4())
    _sessions[token] = body.email
    return {"token": token}


@app.get("/jogos", status_code=status.HTTP_200_OK)
def listar_jogos(_token: str = Depends(_bearer_token)) -> list[dict]:
    return [dict(id=i, **_games[i]) for i in sorted(_games.keys())]


@app.get("/jogos/{jogo_id}", status_code=status.HTTP_200_OK)
def obter_jogo(jogo_id: int, _token: str = Depends(_bearer_token)) -> dict:
    if jogo_id not in _games:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Jogo não encontrado")
    return dict(id=jogo_id, **_games[jogo_id])


@app.post("/jogos", status_code=status.HTTP_201_CREATED)
def criar_jogo(body: JogoCreate, _token: str = Depends(_bearer_token)) -> dict:
    global _next_id
    jid = _next_id
    _next_id += 1
    _games[jid] = {
        "nome": body.nome,
        "genero": body.genero,
        "ano": body.ano,
        "tipo": body.tipo,
        "nota": body.nota,
        "review": body.review,
    }
    return dict(id=jid, **_games[jid])


@app.put("/jogos/{jogo_id}", status_code=status.HTTP_200_OK)
def atualizar_jogo(
    jogo_id: int,
    body: JogoUpdate,
    _token: str = Depends(_bearer_token),
) -> dict:
    if jogo_id not in _games:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Jogo não encontrado")
    current = _games[jogo_id].copy()
    if body.nome is not None:
        current["nome"] = body.nome
    if body.genero is not None:
        current["genero"] = body.genero
    if body.ano is not None:
        current["ano"] = body.ano
    if body.tipo is not None:
        current["tipo"] = body.tipo
    if body.nota is not None:
        current["nota"] = body.nota
    if body.review is not None:
        current["review"] = body.review
    _games[jogo_id] = current
    return dict(id=jogo_id, **_games[jogo_id])


@app.delete("/jogos/{jogo_id}", status_code=status.HTTP_204_NO_CONTENT)
def apagar_jogo(jogo_id: int, _token: str = Depends(_bearer_token)) -> None:
    if jogo_id not in _games:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Jogo não encontrado")
    del _games[jogo_id]
    return None
