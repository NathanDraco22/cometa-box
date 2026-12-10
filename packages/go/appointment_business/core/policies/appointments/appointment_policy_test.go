package appointments_test

import (
	"testing"

	"appointment_business/core/policies/appointments"
	"appointment_business/core/policies/common"
	"appointment_business/models"
)

func TestValidateTimeRange(t *testing.T) {
	tests := []struct {
		name    string
		start   int64
		end     int64
		allowed bool
		code    string
	}{
		{"valid", 1000, 2000, true, ""},
		{"equal", 1000, 1000, false, "INVALID_TIME_RANGE"},
		{"inverted", 2000, 1000, false, "INVALID_TIME_RANGE"},
		{"negative timestamps are valid", -2000, -1000, true, ""},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			decision := appointments.AppointmentPolicy{}.
				ValidateTimeRange(test.start, test.end)
			assertDecision(t, decision, test.allowed, test.code)
		})
	}
}

func TestValidateRRule(t *testing.T) {
	valid := "FREQ=DAILY;COUNT=3"
	invalid := "NOT_A_RULE"

	tests := []struct {
		name    string
		rule    *string
		allowed bool
		code    string
	}{
		{"nil means no recurrence", nil, true, ""},
		{"valid rule", &valid, true, ""},
		{"invalid rule", &invalid, false, "INVALID_RRULE"},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			decision := appointments.AppointmentPolicy{}.
				ValidateRRule(test.rule)
			assertDecision(t, decision, test.allowed, test.code)
		})
	}
}

func TestHasOverlapUsesSemiOpenIntervals(t *testing.T) {
	policy := appointments.AppointmentPolicy{}
	existing := [][2]int64{{1000, 2000}}

	tests := []struct {
		name  string
		start int64
		end   int64
		want  bool
	}{
		{"same range", 1000, 2000, true},
		{"inside", 1200, 1500, true},
		{"wraps", 500, 2500, true},
		{"touches the end", 2000, 3000, false},
		{"touches the start", 500, 1000, false},
		{"before", 0, 1000, false},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			if got := policy.HasOverlap(test.start, test.end, existing); got != test.want {
				t.Fatalf("HasOverlap(%d, %d) = %v, want %v", test.start, test.end, got, test.want)
			}
		})
	}
}

func TestIsActiveForOverlap(t *testing.T) {
	tests := []struct {
		name      string
		status    string
		isDeleted bool
		want      bool
	}{
		{"scheduled", string(models.StatusScheduled), false, true},
		{"confirmed", string(models.StatusConfirmed), false, true},
		{"completed", string(models.StatusCompleted), false, false},
		{"cancelled", string(models.StatusCancelled), false, false},
		{"deleted", string(models.StatusScheduled), true, false},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			policy := appointments.AppointmentPolicy{
				Status:    test.status,
				IsDeleted: test.isDeleted,
			}
			if got := policy.IsActiveForOverlap(); got != test.want {
				t.Fatalf("IsActiveForOverlap() = %v, want %v", got, test.want)
			}
		})
	}
}

func TestCanTransitionStatus(t *testing.T) {
	tests := []struct {
		name    string
		current models.AppointmentStatus
		next    models.AppointmentStatus
		allowed bool
		code    string
	}{
		{"scheduled to confirmed", models.StatusScheduled, models.StatusConfirmed, true, ""},
		{"scheduled to cancelled", models.StatusScheduled, models.StatusCancelled, true, ""},
		{"confirmed to completed", models.StatusConfirmed, models.StatusCompleted, true, ""},
		{"completed is terminal", models.StatusCompleted, models.StatusConfirmed, false, "TERMINAL_STATUS"},
		{"cancelled is terminal", models.StatusCancelled, models.StatusConfirmed, false, "TERMINAL_STATUS"},
		{"scheduled cannot skip to completed", models.StatusScheduled, models.StatusCompleted, false, "INVALID_STATUS_TRANSITION"},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			policy := appointments.AppointmentPolicy{Status: string(test.current)}
			decision := policy.CanTransitionStatus(string(test.next))
			assertDecision(t, decision, test.allowed, test.code)
		})
	}
}

func TestCanTransitionRejectsUnknownCurrentStatus(t *testing.T) {
	policy := appointments.AppointmentPolicy{Status: "pending"}
	decision := policy.CanTransitionStatus(string(models.StatusConfirmed))
	assertDecision(t, decision, false, "INVALID_STATUS_TRANSITION")
}

func TestIsRecurring(t *testing.T) {
	blank := "   "
	rule := "FREQ=DAILY"

	if (appointments.AppointmentPolicy{}).IsRecurring() {
		t.Fatal("nil rule must not be recurring")
	}
	if (appointments.AppointmentPolicy{RRule: &blank}).IsRecurring() {
		t.Fatal("blank rule must not be recurring")
	}
	if !(appointments.AppointmentPolicy{RRule: &rule}).IsRecurring() {
		t.Fatal("a rule must be recurring")
	}
}

func TestExceptionOccurrenceIsNotRecurring(t *testing.T) {
	rule := "FREQ=DAILY"
	policy := appointments.AppointmentPolicy{
		RRule:                 &rule,
		IsRecurrenceException: true,
	}
	if !policy.IsRecurring() {
		t.Fatal("the rule must be present")
	}
	if !policy.IsExceptionOccurrence() {
		t.Fatal("the occurrence must be reported as an exception")
	}
}

func assertDecision(t *testing.T, decision common.Decision, allowed bool, code string) {
	t.Helper()
	if decision.Allowed != allowed {
		t.Fatalf("Allowed = %v, want %v", decision.Allowed, allowed)
	}
	if decision.Code != code {
		t.Fatalf("Code = %q, want %q", decision.Code, code)
	}
}
