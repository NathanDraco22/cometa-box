package tools_test

import (
	"slices"
	"testing"
	"time"

	"appointment_business/tools"
)

func TestGeneratePrefixes(t *testing.T) {
	got := tools.GeneratePrefixes("Ana López", "5551")

	want := []string{
		"5", "55", "555", "5551",
		"a", "an", "ana",
		"l", "ló", "lóp", "lópe", "lópez",
	}
	if !slices.Equal(got, want) {
		t.Fatalf("prefixes = %v, want %v", got, want)
	}
}

func TestGeneratePrefixesDeduplicates(t *testing.T) {
	got := tools.GeneratePrefixes("ana", "ANA")
	if !slices.Equal(got, []string{"a", "an", "ana"}) {
		t.Fatalf("prefixes = %v", got)
	}
}

func TestGeneratePrefixesIgnoresEmptyTexts(t *testing.T) {
	if got := tools.GeneratePrefixes("", "  "); len(got) != 0 {
		t.Fatalf("prefixes = %v, want empty", got)
	}
}

func TestNowMsIsInMilliseconds(t *testing.T) {
	now := tools.NowMs()
	expected := time.Now().UTC().UnixMilli()
	if delta := now - expected; delta < -2000 || delta > 2000 {
		t.Fatalf("NowMs() = %d, expected around %d", now, expected)
	}
}

func TestNewUUIDIsUnique(t *testing.T) {
	first := tools.NewUUID()
	second := tools.NewUUID()
	if first == "" || first == second {
		t.Fatalf("uuids = %q, %q", first, second)
	}
}

func TestIsValidRRule(t *testing.T) {
	tests := map[string]bool{
		"FREQ=DAILY;COUNT=3":         true,
		"RRULE:FREQ=WEEKLY;BYDAY=MO": true,
		"":                           false,
		"   ":                        false,
		"NOT_A_RULE":                 false,
		"FREQ=NEVER":                 false,
	}
	for rule, want := range tests {
		if got := tools.IsValid(rule); got != want {
			t.Errorf("IsValid(%q) = %v, want %v", rule, got, want)
		}
	}
}

func TestExpandDailySeriesWithoutExdates(t *testing.T) {
	start := time.Date(2026, 1, 1, 9, 0, 0, 0, time.UTC)

	got := tools.Expand(
		"FREQ=DAILY;COUNT=3",
		start.UnixMilli(),
		start.AddDate(0, 0, -1).UnixMilli(),
		start.AddDate(0, 0, 10).UnixMilli(),
		nil,
	)

	want := []int64{
		start.UnixMilli(),
		start.AddDate(0, 0, 1).UnixMilli(),
		start.AddDate(0, 0, 2).UnixMilli(),
	}
	if !slices.Equal(got, want) {
		t.Fatalf("Expand() = %v, want %v", got, want)
	}
}

func TestExpandRemovesExdates(t *testing.T) {
	start := time.Date(2026, 1, 1, 9, 0, 0, 0, time.UTC)
	second := start.AddDate(0, 0, 1)

	got := tools.Expand(
		"FREQ=DAILY;COUNT=3",
		start.UnixMilli(),
		start.AddDate(0, 0, -1).UnixMilli(),
		start.AddDate(0, 0, 10).UnixMilli(),
		[]int64{second.UnixMilli()},
	)

	want := []int64{start.UnixMilli(), start.AddDate(0, 0, 2).UnixMilli()}
	if !slices.Equal(got, want) {
		t.Fatalf("Expand() = %v, want %v", got, want)
	}
}

func TestExpandClipsToWindow(t *testing.T) {
	start := time.Date(2026, 1, 1, 9, 0, 0, 0, time.UTC)

	got := tools.Expand(
		"FREQ=DAILY;COUNT=10",
		start.UnixMilli(),
		start.AddDate(0, 0, 2).UnixMilli(),
		start.AddDate(0, 0, 4).UnixMilli(),
		nil,
	)

	want := []int64{
		start.AddDate(0, 0, 2).UnixMilli(),
		start.AddDate(0, 0, 3).UnixMilli(),
		start.AddDate(0, 0, 4).UnixMilli(),
	}
	if !slices.Equal(got, want) {
		t.Fatalf("Expand() = %v, want %v", got, want)
	}
}

func TestExpandReturnsNilForInvalidInput(t *testing.T) {
	start := time.Date(2026, 1, 1, 9, 0, 0, 0, time.UTC)
	tests := []struct {
		name        string
		rule        string
		windowStart int64
		windowEnd   int64
	}{
		{"empty rule", "", start.UnixMilli(), start.AddDate(0, 0, 1).UnixMilli()},
		{"invalid rule", "NOPE", start.UnixMilli(), start.AddDate(0, 0, 1).UnixMilli()},
		{"inverted window", "FREQ=DAILY;COUNT=3", start.UnixMilli(), start.AddDate(0, 0, -1).UnixMilli()},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			if got := tools.Expand(test.rule, start.UnixMilli(), test.windowStart, test.windowEnd, nil); got != nil {
				t.Fatalf("Expand() = %v, want nil", got)
			}
		})
	}
}
