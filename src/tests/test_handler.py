import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from handler.handler import create_router
from repository.repository import FigurinhaRepository
from service.service import FigurinhaService


@pytest.fixture
def client(tmp_path):
    repo = FigurinhaRepository(str(tmp_path / "test.db"))
    service = FigurinhaService(repo)
    app = FastAPI()
    app.include_router(create_router(service))
    return TestClient(app)


# --- POST /figurinha ---

def test_criar_figurinha(client):
    res = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"})
    assert res.status_code == 201
    data = res.json()
    assert data["numero"] == "BRA 15"
    assert data["tipo"] == "comum"
    assert "id" in data
    assert "created_at" in data


def test_criar_campo_faltando(client):
    res = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum"})
    assert res.status_code == 400


def test_criar_tipo_invalido(client):
    res = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "raro", "posicao": "Atacante"})
    assert res.status_code == 400


def test_criar_posicao_invalida(client):
    res = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Lateral"})
    assert res.status_code == 400


# --- GET /figurinha ---

def test_listar_vazio(client):
    res = client.get("/figurinha")
    assert res.status_code == 200
    assert res.json() == []


def test_listar_retorna_criadas(client):
    client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"})
    client.post("/figurinha", json={"numero": "BRA 01", "tipo": "brilhante", "posicao": "Goleiro"})
    res = client.get("/figurinha")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_listar_filtro_posicao(client):
    client.post("/figurinha", json={"numero": "BRA 01", "tipo": "comum", "posicao": "Goleiro"})
    client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"})
    res = client.get("/figurinha?posicao=Goleiro")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["posicao"] == "Goleiro"


def test_listar_filtro_tipo(client):
    client.post("/figurinha", json={"numero": "BRA 01", "tipo": "brilhante", "posicao": "Goleiro"})
    client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"})
    res = client.get("/figurinha?tipo=brilhante")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["tipo"] == "brilhante"


def test_listar_filtro_invalido(client):
    res = client.get("/figurinha?posicao=Lateral")
    assert res.status_code == 400


# --- GET /figurinha/{id} ---

def test_buscar_por_id(client):
    criado = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}).json()
    res = client.get(f"/figurinha/{criado['id']}")
    assert res.status_code == 200
    assert res.json()["id"] == criado["id"]


def test_buscar_id_inexistente(client):
    res = client.get("/figurinha/999")
    assert res.status_code == 404


# --- PUT /figurinha/{id} ---

def test_atualizar_figurinha(client):
    criado = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}).json()
    res = client.put(f"/figurinha/{criado['id']}", json={"numero": "BRA 15", "tipo": "brilhante", "posicao": "Atacante"})
    assert res.status_code == 200
    assert res.json()["tipo"] == "brilhante"


def test_atualizar_id_inexistente(client):
    res = client.put("/figurinha/999", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"})
    assert res.status_code == 404


def test_atualizar_tipo_invalido(client):
    criado = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}).json()
    res = client.put(f"/figurinha/{criado['id']}", json={"numero": "BRA 15", "tipo": "raro", "posicao": "Atacante"})
    assert res.status_code == 400


# --- DELETE /figurinha/{id} ---

def test_deletar_figurinha(client):
    criado = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}).json()
    res = client.delete(f"/figurinha/{criado['id']}")
    assert res.status_code == 204


def test_deletar_id_inexistente(client):
    res = client.delete("/figurinha/999")
    assert res.status_code == 404


def test_deletar_e_buscar_retorna_404(client):
    criado = client.post("/figurinha", json={"numero": "BRA 15", "tipo": "comum", "posicao": "Atacante"}).json()
    client.delete(f"/figurinha/{criado['id']}")
    res = client.get(f"/figurinha/{criado['id']}")
    assert res.status_code == 404


# --- GET /booster ---

def _popular(client, n=20):
    tipos = ["comum", "brilhante", "legends_ouro", "legends_prata", "legends_bronze"]
    posicoes = ["Goleiro", "Zagueiro", "Meio-campista", "Atacante"]
    for i in range(n):
        client.post("/figurinha", json={
            "numero": f"TST {i:02d}",
            "tipo": tipos[i % len(tipos)],
            "posicao": posicoes[i % len(posicoes)],
        })


def test_booster_retorna_200(client):
    _popular(client)
    res = client.get("/booster")
    assert res.status_code == 200


def test_booster_retorna_lista(client):
    _popular(client)
    res = client.get("/booster")
    assert isinstance(res.json(), list)


def test_booster_max_15(client):
    _popular(client, n=30)
    for _ in range(5):
        res = client.get("/booster")
        assert len(res.json()) <= 15


def test_booster_respeita_limite_ouro(client):
    _popular(client, n=30)
    for _ in range(5):
        pack = client.get("/booster").json()
        ouro = [c for c in pack if c["tipo"] == "legends_ouro"]
        assert len(ouro) <= 1


def test_booster_respeita_limite_prata(client):
    _popular(client, n=30)
    for _ in range(5):
        pack = client.get("/booster").json()
        prata = [c for c in pack if c["tipo"] == "legends_prata"]
        assert len(prata) <= 2


def test_booster_respeita_limite_bronze(client):
    _popular(client, n=30)
    for _ in range(5):
        pack = client.get("/booster").json()
        bronze = [c for c in pack if c["tipo"] == "legends_bronze"]
        assert len(bronze) <= 3


def test_booster_vazio_sem_figurinhas(client):
    res = client.get("/booster")
    assert res.status_code == 200
    assert res.json() == []
