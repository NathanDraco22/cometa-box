// Package tenant carries the per-request tenant (Servin) in the Go
// context.Context.
//
// This replaces the Python contextvars-based AppointmentContext. Every MongoDB
// access resolves the database name from the context, so one process can serve
// several tenants without sharing collections.
package tenant

import (
	"context"
	"os"
)

// DefaultDatabase is used when no tenant is present and MONGODB_DB_NAME is
// unset (single-tenant/dev mode).
const DefaultDatabase = "appointment_db"

// Context is the immutable tenant information carried by a request.
type Context struct {
	Nickname string
	BranchID string
}

type contextKey struct{}

// With stores the tenant in ctx.
func With(ctx context.Context, value Context) context.Context {
	return context.WithValue(ctx, contextKey{}, value)
}

// From recovers the tenant from ctx.
func From(ctx context.Context) (Context, bool) {
	if ctx == nil {
		return Context{}, false
	}
	value, ok := ctx.Value(contextKey{}).(Context)
	return value, ok
}

// Nickname returns the current tenant nickname, if any.
func Nickname(ctx context.Context) (string, bool) {
	value, ok := From(ctx)
	if !ok || value.Nickname == "" {
		return "", false
	}
	return value.Nickname, true
}

// DefaultDatabaseName reads MONGODB_DB_NAME or falls back to DefaultDatabase.
func DefaultDatabaseName() string {
	if name := os.Getenv("MONGODB_DB_NAME"); name != "" {
		return name
	}
	return DefaultDatabase
}

// ResolveDatabase resolves a database name using the same precedence as the
// Python package: explicit value -> tenant context -> environment -> default.
func ResolveDatabase(ctx context.Context, explicit string) string {
	if explicit != "" {
		return explicit
	}
	if nickname, ok := Nickname(ctx); ok {
		return nickname
	}
	return DefaultDatabaseName()
}
