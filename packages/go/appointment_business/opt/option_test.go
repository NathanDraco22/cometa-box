package opt_test

import (
	"testing"

	"appointment_business/opt"
)

func TestOptionReportsWhetherItWasSet(t *testing.T) {
	unset := opt.Unset[string]()
	if _, ok := unset.Get(); ok {
		t.Fatal("an unset option must report ok=false")
	}
	if got := unset.Or("fallback"); got != "fallback" {
		t.Fatalf("Or() = %q, want fallback", got)
	}

	set := opt.Some("value")
	if value, ok := set.Get(); !ok || value != "value" {
		t.Fatalf("Get() = (%q, %v), want (value, true)", value, ok)
	}
	if got := set.Or("fallback"); got != "value" {
		t.Fatalf("Or() = %q, want value", got)
	}
}

func TestOptionDistinguishesZeroValueFromUnset(t *testing.T) {
	empty := opt.Some("")
	value, ok := empty.Get()
	if !ok {
		t.Fatal("an explicit empty string must be reported as set")
	}
	if value != "" {
		t.Fatalf("value = %q, want empty", value)
	}
}

func TestOptionCanRepresentExplicitNull(t *testing.T) {
	explicitNull := opt.Some[*string](nil)
	value, ok := explicitNull.Get()
	if !ok {
		t.Fatal("explicit null must be reported as set")
	}
	if value != nil {
		t.Fatalf("value = %q, want nil", *value)
	}
}

func TestPtr(t *testing.T) {
	pointer := opt.Ptr(42)
	if pointer == nil || *pointer != 42 {
		t.Fatalf("Ptr(42) = %v", pointer)
	}
}
