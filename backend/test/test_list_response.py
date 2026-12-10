from appointment_business.repos.v1.clients.models.client_model import ClientInDb
from responses.v1.list_response import ListResponse


def test_list_response_uses_count_and_data() -> None:
    client = ClientInDb(
        id="client-1",
        fullName="Ana Pérez",
        phone="5551234",
        createdAt=1_700_000_000_000,
    )

    response = ListResponse[ClientInDb](count=1, data=[client])

    assert response.model_dump()["count"] == 1
    assert len(response.model_dump()["data"]) == 1
    assert "items" not in response.model_dump()
