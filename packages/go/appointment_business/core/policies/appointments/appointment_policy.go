// Package appointments holds the pure decisions about a single appointment:
// time range, recurrence, overlap and status transitions.
package appointments

import (
	"strings"

	"appointment_business/core/policies/common"
	"appointment_business/models"
	"appointment_business/tools"
)

// activeOverlapStatuses are the statuses that still block a time slot.
var activeOverlapStatuses = map[string]struct{}{
	string(models.StatusScheduled): {},
	string(models.StatusConfirmed): {},
}

// allowedTransitions is the status state machine.
var allowedTransitions = map[string]map[string]struct{}{
	string(models.StatusScheduled): {
		string(models.StatusConfirmed): {},
		string(models.StatusCancelled): {},
		string(models.StatusNoShow):    {},
	},
	string(models.StatusConfirmed): {
		string(models.StatusCompleted): {},
		string(models.StatusCancelled): {},
		string(models.StatusNoShow):    {},
	},
	string(models.StatusCompleted): {},
	string(models.StatusCancelled): {},
	string(models.StatusNoShow):    {},
}

// terminalStatuses cannot transition anywhere.
var terminalStatuses = map[string]struct{}{
	string(models.StatusCompleted): {},
	string(models.StatusCancelled): {},
	string(models.StatusNoShow):    {},
}

// AppointmentPolicy is an immutable snapshot used to make decisions.
type AppointmentPolicy struct {
	Status                string
	StartAt               int64
	EndAt                 int64
	RRule                 *string
	IsDeleted             bool
	IsRecurrenceException bool
}

// ValidateTimeRange rejects empty or inverted ranges.
func (p AppointmentPolicy) ValidateTimeRange(startAt, endAt int64) common.Decision {
	if endAt <= startAt {
		return common.Deny(
			"INVALID_TIME_RANGE",
			"La hora de fin debe ser posterior a la hora de inicio.",
		)
	}
	return common.Allow()
}

// ValidateRRule accepts nil (no recurrence) and rejects invalid syntax.
func (p AppointmentPolicy) ValidateRRule(rule *string) common.Decision {
	if rule == nil {
		return common.Allow()
	}
	if !tools.IsValid(*rule) {
		return common.Deny(
			"INVALID_RRULE",
			"La regla de recurrencia RRULE no es válida.",
		)
	}
	return common.Allow()
}

// IsRecurring reports whether the appointment has a non-empty rule.
func (p AppointmentPolicy) IsRecurring() bool {
	return p.RRule != nil && strings.TrimSpace(*p.RRule) != ""
}

// IsExceptionOccurrence reports whether the occurrence belongs to a series
// without repeating it.
func (p AppointmentPolicy) IsExceptionOccurrence() bool {
	return p.IsRecurrenceException
}

// IsActiveForOverlap reports whether the appointment can still block a slot.
func (p AppointmentPolicy) IsActiveForOverlap() bool {
	if p.IsDeleted {
		return false
	}
	_, active := activeOverlapStatuses[p.Status]
	return active
}

// HasOverlap checks the semi-open [start, end) intersection against ranges.
func (p AppointmentPolicy) HasOverlap(
	candidateStart int64,
	candidateEnd int64,
	existingRanges [][2]int64,
) bool {
	for _, existing := range existingRanges {
		if candidateStart < existing[1] && candidateEnd > existing[0] {
			return true
		}
	}
	return false
}

// CanTransitionStatus validates the status state machine.
func (p AppointmentPolicy) CanTransitionStatus(next string) common.Decision {
	transitions, known := allowedTransitions[p.Status]
	if !known {
		return common.Deny(
			"INVALID_STATUS_TRANSITION",
			"Estado actual desconocido: "+p.Status+".",
		)
	}
	if _, terminal := terminalStatuses[p.Status]; terminal {
		return common.Deny(
			"TERMINAL_STATUS",
			"El estado '"+p.Status+"' no admite transiciones.",
		)
	}
	if _, allowed := transitions[next]; !allowed {
		return common.Deny(
			"INVALID_STATUS_TRANSITION",
			"No se puede pasar de '"+p.Status+"' a '"+next+"'.",
		)
	}
	return common.Allow()
}
