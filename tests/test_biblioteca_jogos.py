"""
Suíte de testes — Biblioteca de Jogos (autenticação + CRUD)
===========================================================

Duas abordagens no mesmo ficheiro:

1) *Integração* (`TestBibliotecaJogosIntegracao`): usa `TestClient` do FastAPI/Starlette.
   A aplicação corre na mesma memória do processo de testes — **não** precisas de
   `uvicorn` a escutar num porto.

2) *HTTP real* (`TestBibliotecaJogosHttp`): usa `requests` contra a URL configurável
   (`--api-base-url` ou variável `API_BASE_URL`; por defeito `http://127.0.0.1:8000`),
   como um cliente móvel faria.

Como correr
-----------

    cd /caminho/para/Automated-Testing-API
    pip install -r requirements.txt

Só integração (rápido, sem servidor — testa o `main.py` *deste* repositório):

    pytest tests/test_biblioteca_jogos.py::TestBibliotecaJogosIntegracao -v

Só chamadas HTTP contra a API de *um* aluno (URL explícita; o aluno tem de ter a API no ar):

    pytest tests/test_biblioteca_jogos.py::TestBibliotecaJogosHttp -v \
        --api-base-url=https://projeto-do-aluno.example.com

    # alternativa equivalente:
    API_BASE_URL=https://projeto-do-aluno.example.com pytest tests/...::TestBibliotecaJogosHttp -v

Avaliar vários alunos (exemplo em bash): corre uma vez por URL e guarda o relatório.

    for url in "http://127.0.0.1:8001" "http://127.0.0.1:8002" "https://aluno3.onrender.com"; do
      slug=$(echo "$url" | sed 's|https\\?://||;s|/|_|g')
      pytest tests/test_biblioteca_jogos.py::TestBibliotecaJogosHttp -v \
        --api-base-url="$url" --tb=short -q || true
      pytest tests/test_biblioteca_jogos.py::TestBibliotecaJogosHttp --api-base-url="$url" \
        --junitxml="relatorio-${slug}.xml" || true
    done

Nota para professores: os testes de *integração* importam o `main.py` **deste** repo.
Para corrigir trabalhos dos alunos, usa sobretudo `TestBibliotecaJogosHttp` + `--api-base-url`.
O contrato assumido é o do enunciado (rotas, JSON com `token`, CRUD em `/jogos`, Bearer).
Se um aluno usar outro formato de corpo ou auth, convém alinhar `tests/support.py`.

Tudo (integração sempre; HTTP faz skip se o servidor não estiver up):

    pytest tests/ -v

Separar em dois ficheiros (opcional)
-----------------------------------

- Move `TestBibliotecaJogosIntegracao` para `tests/test_integracao_jogos.py`.
- Move `TestBibliotecaJogosHttp` para `tests/test_http_jogos.py`.
- Mantém `conftest.py` com fixtures e constantes partilhadas.
"""

from __future__ import annotations

import pytest
import requests

from tests.support import (
    LOGIN_EMAIL_VALIDO,
    LOGIN_PASSWORD_VALIDO,
    auth_headers,
    payload_jogo_atualizado,
    payload_jogo_exemplo,
)


def _login_json(cliente, email: str, password: str):
    return cliente.post("/login", json={"email": email, "password": password})


class TestBibliotecaJogosIntegracao:
    """Testes de integração com TestClient (sem servidor HTTP externo)."""

    def test_login_sucesso_retorna_200_e_token(self, cliente_integracao):
        r = _login_json(cliente_integracao, LOGIN_EMAIL_VALIDO, LOGIN_PASSWORD_VALIDO)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "token" in body
        assert isinstance(body["token"], str)
        assert len(body["token"]) > 0

    def test_login_falha_credenciais_invalidas(self, cliente_integracao):
        r = _login_json(cliente_integracao, LOGIN_EMAIL_VALIDO, "password_errada")
        assert r.status_code == 401

        r2 = _login_json(cliente_integracao, "outro@esoft.com", LOGIN_PASSWORD_VALIDO)
        assert r2.status_code == 401

    def test_ciclo_crud_completo(self, cliente_integracao):
        # --- Autenticação ---
        login = _login_json(cliente_integracao, LOGIN_EMAIL_VALIDO, LOGIN_PASSWORD_VALIDO)
        assert login.status_code == 200
        token = login.json()["token"]
        hdrs = auth_headers(token)

        # --- Criação POST /jogos ---
        criar = cliente_integracao.post("/jogos", json=payload_jogo_exemplo(), headers=hdrs)
        assert criar.status_code == 201, criar.text
        criado = criar.json()
        assert "id" in criado
        jogo_id = criado["id"]
        assert criado["nome"] == payload_jogo_exemplo()["nome"]

        # --- Leitura GET /jogos (lista) ---
        lista = cliente_integracao.get("/jogos", headers=hdrs)
        assert lista.status_code == 200
        ids = {item["id"] for item in lista.json()}
        assert jogo_id in ids

        # --- Leitura GET /jogos/{id} ---
        um = cliente_integracao.get(f"/jogos/{jogo_id}", headers=hdrs)
        assert um.status_code == 200
        detalhe = um.json()
        assert detalhe["id"] == jogo_id
        assert detalhe["nome"] == payload_jogo_exemplo()["nome"]

        # --- Atualização PUT /jogos/{id} ---
        atual = payload_jogo_atualizado()
        put = cliente_integracao.put(f"/jogos/{jogo_id}", json=atual, headers=hdrs)
        assert put.status_code == 200, put.text
        atualizado = put.json()
        assert atualizado["nome"] == atual["nome"]
        assert atualizado["genero"] == atual["genero"]
        assert atualizado["nota"] == atual["nota"]

        refetch = cliente_integracao.get(f"/jogos/{jogo_id}", headers=hdrs)
        assert refetch.json()["nome"] == atual["nome"]

        # --- Remoção DELETE /jogos/{id} ---
        delete = cliente_integracao.delete(f"/jogos/{jogo_id}", headers=hdrs)
        assert delete.status_code == 204

        # --- GET ao mesmo id deve falhar (404) ---
        gone = cliente_integracao.get(f"/jogos/{jogo_id}", headers=hdrs)
        assert gone.status_code == 404


@pytest.mark.http
class TestBibliotecaJogosHttp:
    """Testes com `requests` contra URL configurável (localhost ou produção)."""

    def test_login_sucesso_retorna_200_e_token(self, servidor_http_disponivel: str):
        url = servidor_http_disponivel
        r = requests.post(
            f"{url}/login",
            json={"email": LOGIN_EMAIL_VALIDO, "password": LOGIN_PASSWORD_VALIDO},
            timeout=10,
        )
        assert r.status_code == 200, r.text
        assert "token" in r.json()

    def test_login_falha(self, servidor_http_disponivel: str):
        url = servidor_http_disponivel
        r = requests.post(
            f"{url}/login",
            json={"email": LOGIN_EMAIL_VALIDO, "password": "errado"},
            timeout=10,
        )
        assert r.status_code == 401

    def test_ciclo_crud_completo(self, servidor_http_disponivel: str):
        url = servidor_http_disponivel
        login = requests.post(
            f"{url}/login",
            json={"email": LOGIN_EMAIL_VALIDO, "password": LOGIN_PASSWORD_VALIDO},
            timeout=10,
        )
        assert login.status_code == 200
        token = login.json()["token"]
        hdrs = auth_headers(token)

        criar = requests.post(f"{url}/jogos", json=payload_jogo_exemplo(), headers=hdrs, timeout=10)
        assert criar.status_code == 201, criar.text
        jogo_id = criar.json()["id"]

        lista = requests.get(f"{url}/jogos", headers=hdrs, timeout=10)
        assert lista.status_code == 200
        assert jogo_id in {x["id"] for x in lista.json()}

        um = requests.get(f"{url}/jogos/{jogo_id}", headers=hdrs, timeout=10)
        assert um.status_code == 200
        assert um.json()["nome"] == payload_jogo_exemplo()["nome"]

        atual = payload_jogo_atualizado()
        put = requests.put(f"{url}/jogos/{jogo_id}", json=atual, headers=hdrs, timeout=10)
        assert put.status_code == 200, put.text
        corpo_put = put.json()
        assert corpo_put["nome"] == atual["nome"]
        assert corpo_put.get("nota") == atual.get("nota")

        delete = requests.delete(f"{url}/jogos/{jogo_id}", headers=hdrs, timeout=10)
        assert delete.status_code == 204

        gone = requests.get(f"{url}/jogos/{jogo_id}", headers=hdrs, timeout=10)
        assert gone.status_code == 404
