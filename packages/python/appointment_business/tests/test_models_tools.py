from appointment_business.repos.v1.clients.models.client_model import ClientInDb
from appointment_business.repos.v1.users.models.user_model import UserInDb
from appointment_business.tools.search_tools import SearchTools
from appointment_business.tools.time_tools import TimeTools


def test_time_tools_returns_unix_milliseconds() -> None:
    now = TimeTools.get_now_in_milliseconds()

    assert isinstance(now, int)
    assert now > 0


def test_search_tools_generates_word_prefixes() -> None:
    prefixes = SearchTools.generate_prefixes("Ana Pérez", None, "555")

    assert "a" in prefixes
    assert "ana" in prefixes
    assert "pé" in prefixes
    assert "pérez" in prefixes
    assert "5" in prefixes
    assert "555" in prefixes
    assert prefixes == sorted(prefixes)


def test_user_in_db_hides_password_from_serialization() -> None:
    user = UserInDb(
        id="0001",
        username="admin",
        fullName="Admin User",
        password="hashed-password",
        role="admin",
        accessLevel=100,
        createdAt=1_700_000_000_000,
    )

    dumped = user.model_dump()

    assert "password" not in dumped
    assert user.password == "hashed-password"
    assert dumped["updatedAt"] is None
    assert dumped["isDeleted"] is False
    assert dumped["searchPrefixes"] == []


def test_client_in_db_audit_defaults() -> None:
    client = ClientInDb(
        id="client-1",
        fullName="Ana Pérez",
        phone="5551234",
        createdAt=1_700_000_000_000,
    )

    assert client.updatedAt is None
    assert client.isDeleted is False
    assert client.email is None
