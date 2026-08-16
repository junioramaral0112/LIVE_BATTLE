"""
Live Battle — Fixtures de teste.

Banco de dados isolado (SQLite temporário), singletons resetados entre
testes, usuário demo e client autenticado prontos para uso.
NUNCA conecta no TikTok real — TIKTOK_USER vazio em testes.
"""
import os
import tempfile
from pathlib import Path

# ── Ambiente de teste ANTES de importar a aplicação ──
_TMP_DB = Path(tempfile.gettempdir()) / "livebattle_tests.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-0123456789-abcdefghij"
os.environ["TIKTOK_USER"] = ""
os.environ["DEMO_EMAIL"] = "demo@livebattle.app"
os.environ["DEMO_PASSWORD"] = "demo1234"
os.environ["ENV"] = "test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.engine.bus import bus  # noqa: E402
from app.integrations.manager import provider_manager  # noqa: E402
from app.main import app  # noqa: E402
from app.services.live_service import manager  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    """Banco limpo e singletons resetados a cada teste."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    manager._states.clear()
    bus._subs.clear()
    provider_manager._providers.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def demo_token(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "demo@livebattle.app", "password": "demo1234"},
    )
    assert res.status_code == 200, res.text
    return res.json()["token"]


@pytest.fixture
def demo_headers(demo_token):
    return {"Authorization": f"Bearer {demo_token}"}


@pytest.fixture
def demo_battle(client, demo_headers):
    """Battle demo do seed (Lula x Bolsonaro) com times e regras."""
    battles = client.get("/api/battles", headers=demo_headers).json()
    assert len(battles) == 1
    return battles[0]


@pytest.fixture
def live_public_id(client, demo_headers, demo_battle):
    """Inicia uma live na battle demo e retorna o public_id."""
    res = client.post(f"/api/battles/{demo_battle['id']}/live/start", headers=demo_headers)
    assert res.status_code == 200, res.text
    return res.json()["public_id"]


def create_battle(client, headers, name="Time Azul x Time Vermelho"):
    res = client.post(
        "/api/battles",
        headers=headers,
        json={
            "name": name,
            "team_a": {"name": "Azul", "color": "#3b82f6"},
            "team_b": {"name": "Vermelho", "color": "#ef4444"},
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def add_rule(client, headers, battle_id, team_id, gift_name, points):
    res = client.post(
        f"/api/battles/{battle_id}/gift-rules",
        headers=headers,
        json={"team_id": team_id, "gift_name": gift_name, "points": points},
    )
    assert res.status_code == 201, res.text
    return res.json()


def simulate(client, headers, public_id, gift_name, username="viewer1", quantity=1):
    return client.post(
        f"/api/lives/{public_id}/simulate",
        headers=headers,
        json={"gift_name": gift_name, "username": username, "quantity": quantity},
    )
