package models_test

import (
	"slices"
	"testing"

	"appointment_business/models"
	"appointment_business/opt"
)

func TestUpdateAppointmentFieldsOnlyIncludesSetValues(t *testing.T) {
	notes := "llamar"

	update := models.UpdateAppointment{
		Title: opt.Some(opt.Ptr("Limpieza")),
		Notes: opt.Some(&notes),
	}

	fields := update.Fields()
	if len(fields) != 2 {
		t.Fatalf("fields = %v, want 2 keys", fields)
	}
	if _, ok := fields["reason"]; ok {
		t.Error("reason must not be present when unset")
	}
	title, ok := fields["title"].(*string)
	if !ok || title == nil || *title != "Limpieza" {
		t.Errorf("title = %v", fields["title"])
	}
	gotNotes, ok := fields["notes"].(*string)
	if !ok || gotNotes == nil || *gotNotes != notes {
		t.Errorf("notes = %v", fields["notes"])
	}
}

func TestUpdateAppointmentFieldsCanWriteExplicitNull(t *testing.T) {
	update := models.UpdateAppointment{Notes: opt.Some[*string](nil)}

	fields := update.Fields()
	value, ok := fields["notes"]
	if !ok {
		t.Fatal("notes must be present to clear the field")
	}

	// Go gotcha: a typed nil pointer stored in an `any` is not equal to nil,
	// because the interface carries the *string type. BSON (and encoding/json)
	// still encode it as null.
	if value == nil {
		t.Fatal("sanity check: the map stores a typed nil pointer")
	}
	pointer, isPointer := value.(*string)
	if !isPointer || pointer != nil {
		t.Fatalf("notes = %v, want a nil *string", value)
	}
}

func TestUpdateAppointmentApplyToOverlaysOnlySetValues(t *testing.T) {
	reason := "Control"
	notes := "viejas"
	target := models.BaseAppointment{
		Reason:  reason,
		Notes:   &notes,
		StartAt: 1000,
		EndAt:   2000,
	}

	update := models.UpdateAppointment{Reason: opt.Some("Nuevo motivo")}
	update.ApplyTo(&target)

	if target.Reason != "Nuevo motivo" {
		t.Errorf("Reason = %q", target.Reason)
	}
	if target.Notes == nil || *target.Notes != notes {
		t.Errorf("Notes = %v, untouched field changed", target.Notes)
	}
	if target.StartAt != 1000 || target.EndAt != 2000 {
		t.Errorf("range = %d..%d, untouched", target.StartAt, target.EndAt)
	}
}

func TestUpdateAppointmentSlotChanged(t *testing.T) {
	tests := []struct {
		name   string
		update models.UpdateAppointment
		want   bool
	}{
		{"nothing", models.UpdateAppointment{}, false},
		{"notes", models.UpdateAppointment{Notes: opt.Some(opt.Ptr("n"))}, false},
		{"status", models.UpdateAppointment{Status: opt.Some(models.StatusConfirmed)}, false},
		{"startAt", models.UpdateAppointment{StartAt: opt.Some(int64(1))}, true},
		{"endAt", models.UpdateAppointment{EndAt: opt.Some(int64(1))}, true},
		{"assignee", models.UpdateAppointment{AssignedUserID: opt.Some("u")}, true},
		{"rrule", models.UpdateAppointment{RRule: opt.Some(opt.Ptr("FREQ=DAILY"))}, true},
		{"exdates", models.UpdateAppointment{RecurrenceExceptionDates: opt.Some([]int64{1})}, true},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			if got := test.update.SlotChanged(); got != test.want {
				t.Fatalf("SlotChanged() = %v, want %v", got, test.want)
			}
		})
	}
}

func TestUpdateClientFieldsOnlyIncludesSetValues(t *testing.T) {
	email := "ana@example.com"
	update := models.UpdateClient{Email: opt.Some(&email)}

	fields := update.Fields()
	if len(fields) != 1 {
		t.Fatalf("fields = %v, want 1 key", fields)
	}
	if got, ok := fields["email"].(*string); !ok || got == nil || *got != email {
		t.Fatalf("email = %v", fields["email"])
	}
	if _, ok := fields["phone"]; ok {
		t.Error("phone must not be present when unset")
	}
}

func TestCloneCopiesSlices(t *testing.T) {
	original := models.AppointmentInDb{
		BaseAppointment: models.BaseAppointment{
			RecurrenceExceptionDates: []int64{1, 2},
		},
		SearchPrefixes: []string{"a"},
	}

	cloned := original.Clone()
	cloned.RecurrenceExceptionDates[0] = 99
	cloned.SearchPrefixes[0] = "b"

	if original.RecurrenceExceptionDates[0] != 1 {
		t.Error("Clone must copy RecurrenceExceptionDates")
	}
	if original.SearchPrefixes[0] != "a" {
		t.Error("Clone must copy SearchPrefixes")
	}
	if !slices.Equal(cloned.RecurrenceExceptionDates, []int64{99, 2}) {
		t.Errorf("cloned dates = %v", cloned.RecurrenceExceptionDates)
	}
}
