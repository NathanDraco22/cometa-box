package models

import (
	"strings"

	"appointment_business/core/apperrors"
)

// AppointmentStatus is the appointment lifecycle state.
type AppointmentStatus string

const (
	StatusScheduled AppointmentStatus = "scheduled"
	StatusConfirmed AppointmentStatus = "confirmed"
	StatusCompleted AppointmentStatus = "completed"
	StatusCancelled AppointmentStatus = "cancelled"
	StatusNoShow    AppointmentStatus = "no_show"
)

// IsValid reports whether the status is one of the known values.
func (s AppointmentStatus) IsValid() bool {
	switch s {
	case StatusScheduled, StatusConfirmed, StatusCompleted, StatusCancelled, StatusNoShow:
		return true
	default:
		return false
	}
}

// Modality is how the appointment is delivered.
type Modality string

const (
	ModalityInPerson Modality = "in_person"
	ModalityRemote   Modality = "remote"
)

// IsValid reports whether the modality is one of the known values.
func (m Modality) IsValid() bool {
	return m == ModalityInPerson || m == ModalityRemote
}

// Priority is the appointment urgency.
type Priority string

const (
	PriorityNormal Priority = "normal"
	PriorityUrgent Priority = "urgent"
)

// IsValid reports whether the priority is one of the known values.
func (p Priority) IsValid() bool {
	return p == PriorityNormal || p == PriorityUrgent
}

// BaseAppointment holds every business field of an appointment.
//
// Pointer fields mirror the nullable columns of the Python model. Tags have no
// `omitempty` on purpose: Python's model_dump() writes explicit nulls, so a nil
// pointer must be stored as null to keep the documents identical.
type BaseAppointment struct {
	Title                    *string           `bson:"title"`
	Reason                   string            `bson:"reason"`
	ServiceType              *string           `bson:"serviceType"`
	Modality                 Modality          `bson:"modality"`
	Location                 *string           `bson:"location"`
	Priority                 Priority          `bson:"priority"`
	ClientID                 string            `bson:"clientId"`
	ClientName               string            `bson:"clientName"`
	ClientPhone              string            `bson:"clientPhone"`
	AssignedUserID           string            `bson:"assignedUserId"`
	AssignedUserName         string            `bson:"assignedUserName"`
	CreatedByUserID          string            `bson:"createdByUserId"`
	StartAt                  int64             `bson:"startAt"`
	EndAt                    int64             `bson:"endAt"`
	Status                   AppointmentStatus `bson:"status"`
	ConfirmedAt              *int64            `bson:"confirmedAt"`
	CancelledReason          *string           `bson:"cancelledReason"`
	Notes                    *string           `bson:"notes"`
	InternalNotes            *string           `bson:"internalNotes"`
	SourceRequestID          *string           `bson:"sourceRequestId"`
	RRule                    *string           `bson:"rrule"`
	RecurrenceSeriesID       *string           `bson:"recurrenceSeriesId"`
	RecurrenceExceptionDates []int64           `bson:"recurrenceExceptionDates"`
	IsRecurrenceException    bool              `bson:"isRecurrenceException"`
	OriginalStartAt          *int64            `bson:"originalStartAt"`
}

// CreateAppointment is what the repository receives to create a document.
//
// It is an alias instead of a distinct type: there is no extra validation to
// perform at parse time in the package, and the alias keeps conversions free.
type CreateAppointment = BaseAppointment

// AppointmentInDb is the stored document.
type AppointmentInDb struct {
	BaseAppointment `bson:",inline"`
	ID              string   `bson:"id"`
	SearchPrefixes  []string `bson:"searchPrefixes"`
	CreatedAt       int64    `bson:"createdAt"`
	UpdatedAt       *int64   `bson:"updatedAt"`
	IsDeleted       bool     `bson:"isDeleted"`
}

// ApplyDefaults mirrors the Pydantic defaults. Call it after decoding a
// CreateAppointment from an untrusted source (HTTP body, message queue...).
func (a *BaseAppointment) ApplyDefaults() {
	if a.Modality == "" {
		a.Modality = ModalityInPerson
	}
	if a.Priority == "" {
		a.Priority = PriorityNormal
	}
	if a.Status == "" {
		a.Status = StatusScheduled
	}
	if a.RecurrenceExceptionDates == nil {
		a.RecurrenceExceptionDates = []int64{}
	}
}

// Validate checks the invariants that Pydantic enforces at parse time.
//
// The package has no HTTP parsing layer yet, so this is the temporary stand-in.
// It is slightly stricter than Pydantic: required strings must be non-empty,
// because a Go zero value cannot distinguish "missing" from "".
func (a BaseAppointment) Validate() error {
	switch {
	case !a.Modality.IsValid():
		return apperrors.New("VALIDATION_ERROR", "modality inválida")
	case !a.Priority.IsValid():
		return apperrors.New("VALIDATION_ERROR", "priority inválida")
	case !a.Status.IsValid():
		return apperrors.New("VALIDATION_ERROR", "status inválido")
	}

	required := []struct {
		field string
		value string
	}{
		{"reason", a.Reason},
		{"clientId", a.ClientID},
		{"clientName", a.ClientName},
		{"clientPhone", a.ClientPhone},
		{"assignedUserId", a.AssignedUserID},
		{"assignedUserName", a.AssignedUserName},
		{"createdByUserId", a.CreatedByUserID},
	}
	for _, requiredField := range required {
		if strings.TrimSpace(requiredField.value) == "" {
			return apperrors.New(
				"VALIDATION_ERROR",
				requiredField.field+" es obligatorio",
			)
		}
	}
	return nil
}

// Clone returns a deep-enough copy: slices are copied, pointers are shared but
// never mutated by the package, which is safe for read-only projections.
func (a AppointmentInDb) Clone() AppointmentInDb {
	copied := a
	if a.RecurrenceExceptionDates != nil {
		copied.RecurrenceExceptionDates = append(
			[]int64(nil), a.RecurrenceExceptionDates...,
		)
	}
	if a.SearchPrefixes != nil {
		copied.SearchPrefixes = append([]string(nil), a.SearchPrefixes...)
	}
	return copied
}
