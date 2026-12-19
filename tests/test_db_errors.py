import pytest
import requests

from moneywise import db

URL = "postgresql://user:secret@host.example/db"


def test_connection_failure_hides_connection_details(monkeypatch):
    def post(*args, **kwargs):
        raise requests.ConnectionError(f"could not reach {URL}")

    monkeypatch.setattr(db.requests, "post", post)
    with pytest.raises(db.DatabaseError) as caught:
        db.Database(URL).execute("SELECT 1")
    assert "secret" not in str(caught.value)
    assert caught.value.__context__ is None
