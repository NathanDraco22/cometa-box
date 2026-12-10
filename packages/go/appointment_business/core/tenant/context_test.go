package tenant_test

import (
	"context"
	"testing"

	"appointment_business/core/tenant"
)

func TestResolveDatabasePrecedence(t *testing.T) {
	t.Setenv("MONGODB_DB_NAME", "env_db")

	empty := context.Background()
	if got := tenant.ResolveDatabase(empty, ""); got != "env_db" {
		t.Fatalf("empty context = %q, want env_db", got)
	}
	if got := tenant.ResolveDatabase(empty, "explicit_db"); got != "explicit_db" {
		t.Fatalf("explicit = %q, want explicit_db", got)
	}

	withTenant := tenant.With(empty, tenant.Context{Nickname: "acme"})
	if got := tenant.ResolveDatabase(withTenant, ""); got != "acme" {
		t.Fatalf("tenant = %q, want acme", got)
	}
	if got := tenant.ResolveDatabase(withTenant, "explicit_db"); got != "explicit_db" {
		t.Fatalf("explicit over tenant = %q, want explicit_db", got)
	}
}

func TestResolveDatabaseFallsBackToDefault(t *testing.T) {
	t.Setenv("MONGODB_DB_NAME", "")

	if got := tenant.ResolveDatabase(context.Background(), ""); got != tenant.DefaultDatabase {
		t.Fatalf("got %q, want %q", got, tenant.DefaultDatabase)
	}
}

func TestNicknameIgnoresEmptyTenant(t *testing.T) {
	ctx := tenant.With(context.Background(), tenant.Context{BranchID: "b1"})
	if _, ok := tenant.Nickname(ctx); ok {
		t.Fatal("an empty nickname must not be reported as present")
	}
}
