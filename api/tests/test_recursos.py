import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    app = create_app(str(tmp_path / "teste.db"))
    with TestClient(app) as c:  # o "with" dispara o lifespan, que cria o banco
        yield c


def test_lista_com_paginacao(client):
    r = client.get("/api/v1/recursos", params={"page_size": 5})
    assert r.status_code == 200
    corpo = r.json()
    assert len(corpo["items"]) == 5
    assert corpo["meta"] == {"page": 1, "page_size": 5, "total": 14, "total_pages": 3}


def test_ultima_pagina_tem_o_resto(client):
    corpo = client.get("/api/v1/recursos", params={"page_size": 5, "page": 3}).json()
    assert len(corpo["items"]) == 4


def test_filtro_por_tema_e_formato(client):
    corpo = client.get("/api/v1/recursos", params={"tema": "ods-13", "formato": "simulador"}).json()
    assert corpo["meta"]["total"] == 2
    assert all(i["tema"]["slug"] == "ods-13" and i["formato"] == "simulador" for i in corpo["items"])


def test_filtro_por_idade(client):
    corpo = client.get("/api/v1/recursos", params={"idade": 13}).json()
    assert all(i["idade_min"] <= 13 <= i["idade_max"] for i in corpo["items"])


def test_formato_invalido_retorna_422_problem_json(client):
    r = client.get("/api/v1/recursos", params={"formato": "filme"})
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["status"] == 422


def test_tema_inexistente_retorna_422(client):
    assert client.get("/api/v1/recursos", params={"tema": "ods-99"}).status_code == 422


def test_page_size_acima_do_maximo_retorna_422(client):
    assert client.get("/api/v1/recursos", params={"page_size": 500}).status_code == 422


def test_detalhe(client):
    r = client.get("/api/v1/recursos/1")
    assert r.status_code == 200
    assert {"titulo", "licenca", "link", "tema", "area_ciencia"} <= r.json().keys()


def test_detalhe_inexistente_retorna_404(client):
    r = client.get("/api/v1/recursos/9999")
    assert r.status_code == 404
    assert r.json()["title"] == "Not Found"


def test_busca_ignora_acentos(client):
    corpo = client.get("/api/v1/busca", params={"q": "agua"}).json()
    assert any("Água" in i["titulo"] or "água" in i["descricao"] for i in corpo["items"])


def test_busca_por_prefixo(client):
    corpo = client.get("/api/v1/busca", params={"q": "estuf"}).json()
    assert any(i["titulo"] == "O Efeito Estufa" for i in corpo["items"])


def test_busca_com_caracteres_especiais_nao_quebra(client):
    r = client.get("/api/v1/busca", params={"q": 'clima" OR *'})
    assert r.status_code == 200


def test_busca_curta_retorna_422(client):
    assert client.get("/api/v1/busca", params={"q": "a"}).status_code == 422


def test_temas_com_total(client):
    temas = client.get("/api/v1/temas").json()
    assert [t["numero_ods"] for t in temas] == [6, 7, 12, 13, 15]
    assert sum(t["total_recursos"] for t in temas) == 14
