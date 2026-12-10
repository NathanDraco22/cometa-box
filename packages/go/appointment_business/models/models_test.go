package models_test

import (
	"testing"

	"go.mongodb.org/mongo-driver/v2/bson"

	"appointment_business/models"
)

func TestAppointmentDocumentShape(t *testing.T) {
	document := models.AppointmentInDb{
		BaseAppointment: models.BaseAppointment{
			Reason:                   "Revisión dental",
			Modality:                 models.ModalityInPerson,
			Priority:                 models.PriorityNormal,
			Status:                   models.StatusScheduled,
			StartAt:                  1000,
			EndAt:                    2000,
			RecurrenceExceptionDates: []int64{},
		},
		ID:             "appointment-1",
		SearchPrefixes: []string{"rev"},
		CreatedAt:      123,
	}

	raw, err := bson.Marshal(document)
	if err != nil {
		t.Fatalf("marshal: %v", err)
	}

	var stored bson.M
	if err := bson.Unmarshal(raw, &stored); err != nil {
		t.Fatalf("unmarshal: %v", err)
	}

	// Embedded struct must be inlined at the top level, not nested.
	for _, key := range []string{
		"reason", "modality", "priority", "status", "startAt", "endAt",
		"id", "createdAt", "searchPrefixes", "recurrenceExceptionDates",
	} {
		if _, ok := stored[key]; !ok {
			t.Errorf("missing top-level key %q: %v", key, stored)
		}
	}

	// Nullable fields without omitempty must be persisted as explicit null,
	// exactly like model_dump() does in Python.
	if value, ok := stored["title"]; !ok || value != nil {
		t.Errorf("title = %v (present=%v), want explicit null", value, ok)
	}
	if value, ok := stored["updatedAt"]; !ok || value != nil {
		t.Errorf("updatedAt = %v (present=%v), want explicit null", value, ok)
	}

	// An empty slice must be [] and not null.
	array, ok := stored["recurrenceExceptionDates"].(bson.A)
	if !ok || len(array) != 0 {
		t.Errorf("recurrenceExceptionDates = %#v, want empty array", stored["recurrenceExceptionDates"])
	}
}

func TestAppointmentDocumentRoundTrip(t *testing.T) {
	title := "Limpieza"
	confirmedAt := int64(1500)
	rule := "FREQ=WEEKLY"

	document := models.AppointmentInDb{
		BaseAppointment: models.BaseAppointment{
			Title:                    &title,
			Reason:                   "Control",
			Modality:                 models.ModalityRemote,
			Priority:                 models.PriorityUrgent,
			Status:                   models.StatusConfirmed,
			ConfirmedAt:              &confirmedAt,
			StartAt:                  1000,
			EndAt:                    2000,
			RRule:                    &rule,
			RecurrenceExceptionDates: []int64{3000},
			AssignedUserID:           "user-1",
		},
		ID:        "appointment-1",
		CreatedAt: 123,
	}

	raw, err := bson.Marshal(document)
	if err != nil {
		t.Fatalf("marshal: %v", err)
	}
	var decoded models.AppointmentInDb
	if err := bson.Unmarshal(raw, &decoded); err != nil {
		t.Fatalf("unmarshal: %v", err)
	}

	if decoded.Title == nil || *decoded.Title != title {
		t.Errorf("Title = %v", decoded.Title)
	}
	if decoded.ConfirmedAt == nil || *decoded.ConfirmedAt != confirmedAt {
		t.Errorf("ConfirmedAt = %v", decoded.ConfirmedAt)
	}
	if decoded.RRule == nil || *decoded.RRule != rule {
		t.Errorf("RRule = %v", decoded.RRule)
	}
	if decoded.AssignedUserID != "user-1" {
		t.Errorf("AssignedUserID = %q", decoded.AssignedUserID)
	}
	if len(decoded.RecurrenceExceptionDates) != 1 ||
		decoded.RecurrenceExceptionDates[0] != 3000 {
		t.Errorf("RecurrenceExceptionDates = %v", decoded.RecurrenceExceptionDates)
	}
}

func TestClientDocumentShape(t *testing.T) {
	document := models.ClientInDb{
		BaseClient: models.BaseClient{
			FullName: "Ana López",
			Phone:    "5551",
		},
		ID:             "client-1",
		SearchPrefixes: []string{"ana"},
		CreatedAt:      123,
	}

	raw, err := bson.Marshal(document)
	if err != nil {
		t.Fatalf("marshal: %v", err)
	}
	var stored bson.M
	if err := bson.Unmarshal(raw, &stored); err != nil {
		t.Fatalf("unmarshal: %v", err)
	}

	for _, key := range []string{"fullName", "phone", "id", "createdAt", "searchPrefixes"} {
		if _, ok := stored[key]; !ok {
			t.Errorf("missing top-level key %q", key)
		}
	}
	if value, ok := stored["email"]; !ok || value != nil {
		t.Errorf("email = %v (present=%v), want explicit null", value, ok)
	}
}

func TestApplyDefaults(t *testing.T) {
	appointment := models.BaseAppointment{}
	appointment.ApplyDefaults()

	if appointment.Modality != models.ModalityInPerson {
		t.Errorf("Modality = %q", appointment.Modality)
	}
	if appointment.Priority != models.PriorityNormal {
		t.Errorf("Priority = %q", appointment.Priority)
	}
	if appointment.Status != models.StatusScheduled {
		t.Errorf("Status = %q", appointment.Status)
	}
	if appointment.RecurrenceExceptionDates == nil {
		t.Error("RecurrenceExceptionDates must be an empty slice, not nil")
	}
}

func TestValidateRejectsMissingRequiredFields(t *testing.T) {
	valid := models.BaseAppointment{
		Reason:           "Control",
		Modality:         models.ModalityInPerson,
		Priority:         models.PriorityNormal,
		Status:           models.StatusScheduled,
		ClientID:         "client-1",
		ClientName:       "Ana",
		ClientPhone:      "5551",
		AssignedUserID:   "user-1",
		AssignedUserName: "Dra. Ruiz",
		CreatedByUserID:  "user-2",
	}
	if err := valid.Validate(); err != nil {
		t.Fatalf("valid appointment rejected: %v", err)
	}

	invalid := valid
	invalid.ClientID = "  "
	if err := invalid.Validate(); err == nil {
		t.Fatal("an empty clientId must be rejected")
	}

	invalid = valid
	invalid.Status = "pending"
	if err := invalid.Validate(); err == nil {
		t.Fatal("an unknown status must be rejected")
	}
}
