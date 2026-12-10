"""Migrate embedded ``Product.account`` data into ``ProductAccounts``.

The script is idempotent and per tenant:

1. Creates the ``ProductAccounts`` indexes and verifies the natural-key unique
   index before writing.
2. The legacy embedded account is copied to ``ORIGIN_BRANCH`` (negative
   ``quantity`` is preserved; invalid cost/prices are normalized to zero).
3. Every other non-deleted branch receives a zero-value account.
4. ``account`` is removed from the product document.

Usage (run from ``backend/``)::

    uv run python scripts/migrate_product_accounts.py --tenant demo
    uv run python scripts/migrate_product_accounts.py --all-tenants
    uv run python scripts/migrate_product_accounts.py --all-tenants --yes
    uv run python scripts/migrate_product_accounts.py --all-tenants --dry-run

Run it **before** deploying the ProductAccounts release so existing stock and
prices keep resolving through ``X-Branch``. ``--all-tenants`` refuses to write
without ``--yes``.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
BACKEND_APP = BACKEND_ROOT / "app"
if str(BACKEND_APP) not in sys.path:
    sys.path.insert(0, str(BACKEND_APP))

from appointment_business.core.tenant import (
    reset_tenant,
    set_tenant,
)
from appointment_business.repos.v1.products import (
    ProductsRepository,
)
from appointment_business.services import MongoService
from appointment_business.services.mongo_collections.v1 import (
    ProductAccountsCollection,
)
from middleware.depends import validate_tenant_nickname

RESERVED_DATABASES = frozenset({"admin", "local", "config"})


async def migrate_tenant(
    nickname: str, *, dry_run: bool = False
) -> dict[str, int]:
    if not validate_tenant_nickname(nickname):
        raise ValueError(
            "Invalid tenant nickname. Use ^[a-z0-9][a-z0-9_-]{1,62}$ "
            "and do not use admin/local/config."
        )

    token = set_tenant(nickname)
    try:
        collection = ProductAccountsCollection.get_instance(nickname)
        if not dry_run:
            await collection.create_indexes()
            if not await collection.has_unique_product_branch_index():
                raise RuntimeError(
                    "ProductAccounts unique index was not created for "
                    f"tenant {nickname}."
                )

        repository = ProductsRepository.get_instance()
        return await repository.migrate_legacy_product_accounts(
            dry_run=dry_run
        )
    finally:
        reset_tenant(token)


async def list_tenant_databases() -> list[str]:
    service = MongoService()
    tenants: list[str] = []
    for database_name in sorted(await service.list_database_names()):
        if database_name in RESERVED_DATABASES:
            continue
        collections = await service.list_collection_names(database_name)
        if "Products" in collections:
            tenants.append(database_name)
    return tenants


async def migrate_all_tenants(
    *, dry_run: bool = False
) -> dict[str, dict[str, int]]:
    results: dict[str, dict[str, int]] = {}
    for database_name in await list_tenant_databases():
        results[database_name] = await migrate_tenant(
            database_name, dry_run=dry_run
        )
    return results


def _print_counts(nickname: str, counts: dict[str, int]) -> None:
    print(
        f"{nickname}: products={counts['products']} "
        f"accounts={counts['accounts']} "
        f"normalized_fields={counts['normalized_fields']}"
    )


async def _run(args: argparse.Namespace) -> int:
    if args.all_tenants:
        tenants = await list_tenant_databases()
        if not tenants:
            print("No tenant databases with a Products collection were found.")
            return 0

        print("Tenant databases with a Products collection:")
        for nickname in tenants:
            print(f"  - {nickname}")

        if not args.yes:
            print(
                "Refusing to migrate without confirmation. "
                "Re-run with --yes."
            )
            return 2

        for nickname in tenants:
            _print_counts(
                nickname,
                await migrate_tenant(nickname, dry_run=args.dry_run),
            )
        return 0

    _print_counts(
        args.tenant,
        await migrate_tenant(args.tenant, dry_run=args.dry_run),
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Copy Product.account into ProductAccounts and $unset the "
            "embedded field."
        )
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--tenant", help="Tenant nickname (database name).")
    target.add_argument(
        "--all-tenants",
        action="store_true",
        help="Migrate every database that contains a Products collection.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm --all-tenants writes.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only count products/accounts; do not write.",
    )
    args = parser.parse_args()

    try:
        return asyncio.run(_run(args))
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except Exception as error:  # noqa: BLE001  # pragma: no cover
        print(f"Migration failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
