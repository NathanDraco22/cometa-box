package tools

import (
	"fmt"
	"sort"
	"strings"
	"time"

	rrule "github.com/teambition/rrule-go"
)

// rruleDateTimeLayout is the iCalendar UTC form used by DTSTART.
const rruleDateTimeLayout = "20060102T150405Z"

// IsValid reports whether rule is a parseable iCalendar RRULE.
//
// Unlike the Python version, an empty string is not a valid rule: callers model
// "no recurrence" with a nil *string, and an empty string is treated as invalid
// input instead of silently ignoring it.
func IsValid(rule string) bool {
	if strings.TrimSpace(rule) == "" {
		return false
	}
	parsed, err := parseRRule(rule, 0)
	return err == nil && parsed != nil
}

// Expand expands rule to Unix milliseconds inside the [windowStart, windowEnd]
// window, removing the occurrences listed in exdates.
//
// A nil/empty rule, an invalid rule or an inconsistent window returns nil. The
// function never panics on domain input.
func Expand(
	rule string,
	dtstartMs int64,
	windowStartMs int64,
	windowEndMs int64,
	exdates []int64,
) []int64 {
	if strings.TrimSpace(rule) == "" || windowEndMs < windowStartMs {
		return nil
	}

	parsed, err := parseRRule(rule, dtstartMs)
	if err != nil || parsed == nil {
		return nil
	}

	occurrences := safeBetween(
		parsed,
		time.UnixMilli(windowStartMs).UTC(),
		time.UnixMilli(windowEndMs).UTC(),
		true,
	)
	if len(occurrences) == 0 {
		return nil
	}

	excluded := make(map[int64]struct{}, len(exdates))
	for _, exdate := range exdates {
		excluded[exdate] = struct{}{}
	}

	unique := make(map[int64]struct{}, len(occurrences))
	for _, occurrence := range occurrences {
		occurrenceMs := occurrence.UTC().UnixMilli()
		if _, skip := excluded[occurrenceMs]; skip {
			continue
		}
		unique[occurrenceMs] = struct{}{}
	}

	result := make([]int64, 0, len(unique))
	for occurrenceMs := range unique {
		result = append(result, occurrenceMs)
	}
	sort.Slice(result, func(i, j int) bool { return result[i] < result[j] })
	return result
}

// parseRRule builds a rule from the Python-style input.
//
// dateutil accepts the start date as a separate parameter; teambition/rrule-go
// requires it inside the RFC string, so the DTSTART line is prepended when the
// caller did not provide a full iCalendar definition.
func parseRRule(rule string, dtstartMs int64) (*rrule.RRule, error) {
	return safeParse(rruleSpec(rule, dtstartMs))
}

func rruleSpec(rule string, dtstartMs int64) string {
	trimmed := strings.TrimSpace(rule)
	upper := strings.ToUpper(trimmed)

	if strings.Contains(upper, "DTSTART") {
		return trimmed
	}

	dtstart := "DTSTART:" +
		time.UnixMilli(dtstartMs).UTC().Format(rruleDateTimeLayout)

	if strings.HasPrefix(upper, "RRULE:") {
		return dtstart + "\n" + trimmed
	}
	return dtstart + "\nRRULE:" + trimmed
}

func safeParse(spec string) (parsed *rrule.RRule, err error) {
	defer func() {
		if recovered := recover(); recovered != nil {
			parsed = nil
			err = fmt.Errorf("invalid rrule: %v", recovered)
		}
	}()
	return rrule.StrToRRule(spec)
}

func safeBetween(
	rule *rrule.RRule,
	after time.Time,
	before time.Time,
	inc bool,
) (occurrences []time.Time) {
	defer func() {
		if recovered := recover(); recovered != nil {
			occurrences = nil
		}
	}()
	return rule.Between(after, before, inc)
}
