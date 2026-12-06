import pytest

import seed
from app import create_app
from app.models import db


@pytest.fixture()
def app():
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://", "TESTING": True})
    with app.app_context():
        seed.popular()
        yield app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


def _headers(client, email):
    token = client.post("/api/login", json={"email": email, "senha": seed.SENHA_DEMO}).json["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def coordenador(client):
    return _headers(client, "ricardo@xpto.example")


@pytest.fixture()
def engenheiro(client):
    return _headers(client, "marcos@xpto.example")


@pytest.fixture()
def arquiteta(client):
    return _headers(client, "ana@xpto.example")
