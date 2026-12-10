import asyncio
from dataclasses import FrozenInstanceError

import pytest

from appointment_business.core.tenant import (
    AppointmentContext,
    appointmentCtx,
    current_database,
    current_tenant,
    reset_tenant,
    resolve_database_direct,
    set_tenant,
)
from appointment_business.core.tenant.provision_tenant import provision_tenant
from appointment_business.repos.v1.app_settings import AppSettingInDb
from appointment_business.services import BaseMongoCollection, MongoService


class DummyCollection(BaseMongoCollection):
    collection_name = "Dummy"


class OtherCollection(BaseMongoCollection):
    collection_name = "Other"


def test_context_defaults_to_no_tenant() -> None:
    assert current_tenant() is None
    assert current_database() is None


def test_context_resolves_database() -> None:
    token = set_tenant("mi-servin")
    try:
        assert current_tenant() == "mi-servin"
        assert current_database() == "mi-servin"
        assert resolve_database_direct() == "mi-servin"
        assert resolve_database_direct("explicit") == "explicit"
    finally:
        reset_tenant(token)

    assert current_tenant() is None


def test_context_falls_back_to_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MONGODB_DB_NAME", "env_db")
    assert resolve_database_direct() == "env_db"


def test_collection_instances_are_cached_per_tenant() -> None:
    tenant_a = DummyCollection.get_instance("tenant-a")
    tenant_a_again = DummyCollection.get_instance("tenant-a")
    tenant_b = DummyCollection.get_instance("tenant-b")

    assert tenant_a is tenant_a_again
    assert tenant_a is not tenant_b
    assert tenant_a.nickname == "tenant-a"
    assert tenant_b.nickname == "tenant-b"


def test_collection_instance_cache_is_not_shared_between_classes() -> None:
    DummyCollection.get_instance("tenant-a")
    OtherCollection.get_instance("tenant-a")

    assert DummyCollection._instances is not OtherCollection._instances
    assert isinstance(DummyCollection._instances["tenant-a"], DummyCollection)
    assert isinstance(OtherCollection._instances["tenant-a"], OtherCollection)


def test_collection_uses_context_when_no_nickname(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, str | None]] = []

    def fake_get_collection(
        self: MongoService,
        collection_name: str,
        database_name: str | None = None,
    ) -> object:
        calls.append((collection_name, database_name))
        return object()

    monkeypatch.setattr(MongoService, "get_collection", fake_get_collection)

    token = set_tenant("tenant-ctx")
    try:
        _ = DummyCollection.get_instance()._collection
        _ = DummyCollection.get_instance("tenant-explicit")._collection
    finally:
        reset_tenant(token)

    assert calls == [
        ("Dummy", "tenant-ctx"),
        ("Dummy", "tenant-explicit"),
    ]


@pytest.mark.asyncio
async def test_context_is_isolated_between_tasks() -> None:
    async def worker(nickname: str) -> str | None:
        token = set_tenant(nickname)
        try:
            await asyncio.sleep(0)
            return current_tenant()
        finally:
            reset_tenant(token)

    results = await asyncio.gather(
        worker("tenant-a"), worker("tenant-b"), worker("tenant-c")
    )

    assert results == ["tenant-a", "tenant-b", "tenant-c"]
    assert current_tenant() is None


@pytest.mark.asyncio
async def test_create_tenant_indexes_targets_each_collection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from appointment_business.services.mongo_collections.v1 import (
        ApiKeysCollection,
        AppointmentRequestsCollection,
        AppointmentsCollection,
        AppSettingsCollection,
        BankAccountsCollection,
        BranchesCollection,
        CashMovementsCollection,
        ClientsCollection,
        CoreSettingsCollection,
        CountersCollection,
        DevolutionsCollection,
        InvoiceCancellationRequestsCollection,
        InvoicesCollection,
        ProductAccountsCollection,
        ProductMovementsCollection,
        ProductsCollection,
        ReceiptCancellationRequestsCollection,
        ReceiptsCollection,
        UsersCollection,
    )

    classes = (
        UsersCollection,
        ClientsCollection,
        AppointmentsCollection,
        AppointmentRequestsCollection,
        BranchesCollection,
        BankAccountsCollection,
        CashMovementsCollection,
        CountersCollection,
        ApiKeysCollection,
        CoreSettingsCollection,
        AppSettingsCollection,
        ProductsCollection,
        ProductAccountsCollection,
        ProductMovementsCollection,
        InvoicesCollection,
        ReceiptsCollection,
        DevolutionsCollection,
        InvoiceCancellationRequestsCollection,
        ReceiptCancellationRequestsCollection,
    )
    seen: list[tuple[str, str | None]] = []

    def make_get_instance(collection_class):
        def get_instance(nickname=None):
            seen.append((collection_class.collection_name, nickname))

            class Fake:
                async def create_indexes(self) -> None:
                    return None

            return Fake()

        return get_instance

    for collection_class in classes:
        monkeypatch.setattr(
            collection_class,
            "get_instance",
            make_get_instance(collection_class),
        )

    await MongoService().create_tenant_indexes("tenant-index")

    assert {name for name, _ in seen} == {
        collection_class.collection_name for collection_class in classes
    }
    assert all(nickname == "tenant-index" for _, nickname in seen)


class FakeUsersRepository:
    def __init__(self) -> None:
        self.created: list[object] = []
        self.users: dict[str, object] = {}

    async def get_user_by_username(self, username: str):
        return self.users.get(username)

    async def create_user(self, create_user):
        self.users[create_user.username] = create_user
        self.created.append(create_user)
        return create_user


class FakeAppSettingsRepository:
    def __init__(self) -> None:
        self.calls: list[str | None] = []

    async def upsert_settings(self, general_chat_id=None):
        self.calls.append(general_chat_id)
        return AppSettingInDb(generalChatId=general_chat_id or "", createdAt=1)


class FakeCoreSettingsRepository:
    def __init__(self) -> None:
        self.provisioned: list[str] = []

    async def mark_provisioned(self, nickname: str):
        self.provisioned.append(nickname)


@pytest.mark.asyncio
async def test_provision_tenant_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import appointment_business.core.tenant.provision_tenant as module

    users = FakeUsersRepository()
    app_settings = FakeAppSettingsRepository()
    core_settings = FakeCoreSettingsRepository()
    index_calls: list[str | None] = []
    context_seen: list[str | None] = []

    original_create_user = users.create_user
    original_upsert = app_settings.upsert_settings
    original_mark = core_settings.mark_provisioned

    async def fake_indexes(self: MongoService, nickname=None) -> None:
        index_calls.append(nickname)
        context_seen.append(current_tenant())

    async def fake_create_user(create_user):
        context_seen.append(current_tenant())
        return await original_create_user(create_user)

    async def fake_upsert(general_chat_id=None):
        context_seen.append(current_tenant())
        return await original_upsert(general_chat_id)

    async def fake_mark(nickname: str):
        context_seen.append(current_tenant())
        return await original_mark(nickname)

    async def fake_default_branch(branch_name=None):
        context_seen.append(current_tenant())

    monkeypatch.setattr(MongoService, "create_tenant_indexes", fake_indexes)
    monkeypatch.setattr(module, "create_default_branch", fake_default_branch)
    monkeypatch.setattr(
        module.UsersRepository, "get_instance", lambda: users
    )
    monkeypatch.setattr(
        module.AppSettingsRepository, "get_instance", lambda: app_settings
    )
    monkeypatch.setattr(
        module.CoreSettingsRepository, "get_instance", lambda: core_settings
    )
    monkeypatch.setattr(users, "create_user", fake_create_user)
    monkeypatch.setattr(app_settings, "upsert_settings", fake_upsert)
    monkeypatch.setattr(core_settings, "mark_provisioned", fake_mark)

    await provision_tenant(
        "tenant-prov",
        owner_name="Owner",
        telegram_chat_id="chat-1",
    )
    await provision_tenant(
        "tenant-prov",
        owner_name="Owner",
        telegram_chat_id="chat-1",
    )

    assert index_calls == ["tenant-prov", "tenant-prov"]
    assert len(users.created) == 1  # the admin is created only once
    assert app_settings.calls == ["chat-1", "chat-1"]
    assert core_settings.provisioned == ["tenant-prov", "tenant-prov"]
    assert context_seen and set(context_seen) == {"tenant-prov"}
    assert current_tenant() is None


@pytest.mark.asyncio
async def test_app_notifier_uses_tenant_app_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from appointment_business.core.app_notifier import AppNotifier
    from appointment_business.repos.v1.appointment_requests import (
        AppointmentRequestInDb,
    )

    class FakeSettingsRepository:
        async def get_settings(self):
            return AppSettingInDb(
                generalChatId="tenant-chat", createdAt=1
            )

    class FakeTelegram:
        def __init__(self) -> None:
            self.sent: list[tuple[str | None, str]] = []

        async def send_message(self, chat_id: str | None, text: str) -> None:
            self.sent.append((chat_id, text))

    monkeypatch.setattr(
        "appointment_business.core.app_notifier.app_notifier"
        ".AppSettingsRepository.get_instance",
        classmethod(lambda cls: FakeSettingsRepository()),
    )
    telegram = FakeTelegram()
    notifier = AppNotifier(telegram=telegram)

    request = AppointmentRequestInDb(
        id="REQ-1",
        requesterName="Ana",
        phone="555",
        reason="Dolor",
        status="pending",
        createdAt=1,
    )
    await notifier.notify_new_request(request)

    assert telegram.sent[0][0] == "tenant-chat"


@pytest.mark.asyncio
async def test_app_notifier_falls_back_to_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from appointment_business.core.app_notifier import AppNotifier
    from appointment_business.repos.v1.appointment_requests import (
        AppointmentRequestInDb,
    )

    class EmptySettingsRepository:
        async def get_settings(self):
            return None

    class FakeTelegram:
        def __init__(self) -> None:
            self.sent: list[tuple[str | None, str]] = []

        async def send_message(self, chat_id: str | None, text: str) -> None:
            self.sent.append((chat_id, text))

    monkeypatch.setenv("TELEGRAM_GENERAL_CHAT_ID", "env-chat")
    monkeypatch.setattr(
        "appointment_business.core.app_notifier.app_notifier"
        ".AppSettingsRepository.get_instance",
        classmethod(lambda cls: EmptySettingsRepository()),
    )
    telegram = FakeTelegram()
    notifier = AppNotifier(telegram=telegram)

    request = AppointmentRequestInDb(
        id="REQ-1",
        requesterName="Ana",
        phone="555",
        reason="Dolor",
        status="pending",
        createdAt=1,
    )
    await notifier.notify_new_request(request)

    assert telegram.sent[0][0] == "env-chat"


def test_appointment_context_is_immutable() -> None:
    context = AppointmentContext(nickname="tenant", branchId="branch-1")
    with pytest.raises(FrozenInstanceError):
        context.nickname = "other"  # type: ignore[misc]
    assert appointmentCtx.get().nickname == ""
