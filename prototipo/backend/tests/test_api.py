"""Smoke tests for the REST API against the demo database (schema.sql + datos.sql.gz).

Run with DATABASE_URL pointing at a database loaded from prototipo/db.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_demo_account_has_pro_plan():
    r = client.get("/api/v1/cuenta")
    assert r.status_code == 200
    assert r.json()["plan"] == "Pro"


def test_catalog_lists_ipsa_issuers():
    r = client.get("/api/v1/activos", params={"limite": 50})
    assert r.status_code == 200
    simbolos = {a["simbolo"] for a in r.json()}
    assert len(simbolos) >= 30
    assert {"SQM-B", "FALABELLA", "COPEC"} <= simbolos


def test_news_are_classified():
    r = client.get("/api/v1/noticias", params={"limite": 20})
    assert r.status_code == 200
    noticias = r.json()
    assert noticias
    assert all(n["titulo"] for n in noticias)


def test_signal_mixes_sentiment_and_technical():
    r = client.get("/api/v1/activos/SQM-B/senal")
    assert r.status_code == 200
    s = r.json()
    assert -1 <= s["valor"] <= 1
    assert -1 <= s["sentimiento"] <= 1
    assert -1 <= s["tecnico"] <= 1
    assert "no recomendación" in s["aviso"]


def test_relationship_map_centers_on_issuer():
    r = client.get("/api/v1/activos/FALABELLA/relaciones")
    assert r.status_code == 200
    assert r.json()["centro"]["simbolo"] == "FALABELLA"


def test_unknown_issuer_returns_404():
    assert client.get("/api/v1/activos/NOEXISTE/senal").status_code == 404


def test_catalog_search_by_name():
    r = client.get("/api/v1/activos", params={"q": "Falabella"})
    assert r.status_code == 200
    assert any(a["simbolo"] == "FALABELLA" for a in r.json())
