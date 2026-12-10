package appointments_test

import (
	"context"
	"slices"
	"sync"
	"testing"
	"time"

	"go.mongodb.org/mongo-driver/v2/bson"

	"appointment_business/core/apperrors"
	"appointment_business/models"
	"appointment_business/opt"
	"appointment_business/repos/v1/appointments"
)

// dayAt returns a UTC timestamp for a fixed January 2026 day/hour.
func dayAt(day, hour int) int64 {
	return time.Date(2026, 1, day, hour, 0, 0, 0, time.UTC).UnixMilli()
}

func minutes(value int64) int64 { return value * 60 * 1000 }

func newAppointment() models.CreateAppointment {
	return models.CreateAppointment{
		Reason:           "Revisión",
		ClientID:         "client-1",
		ClientName:       "Ana López",
		ClientPhone:      "5551",
		AssignedUserID:   "user-1",
		AssignedUserName: "Dra. Ruiz",
		CreatedByUserID:  "user-2",
		StartAt:          dayAt(1, 10),
		EndAt:            dayAt(1, 11),
	}
}

func TestCreateAssignsIdentityAndPrefixes(t *testing.T) {
	repo := appointments.New(newFakeDataSource())

	created, err := repo.Create(context.Background(), newAppointment())
	if err != nil {
		t.Fatalf("Create: %v", err)
	}

	if created.ID == "" {
		t.Error("ID must be generated")
	}
	if created.CreatedAt <= 0 {
		t.Errorf("CreatedAt = %d", created.CreatedAt)
	}
	if created.Status != models.StatusScheduled {
		t.Errorf("Status = %q, want scheduled", created.Status)
	}
	if created.Modality != models.ModalityInPerson {
		t.Errorf("Modality = %q, want in_person", created.Modality)
	}
	if created.Priority != models.PriorityNormal {
		t.Errorf("Priority = %q, want normal", created.Priority)
	}
	if created.RecurrenceExceptionDates == nil {
		t.Error("RecurrenceExceptionDates must be an empty slice")
	}
	if !slices.Contains(created.SearchPrefixes, "revisi") {
		t.Errorf("SearchPrefixes = %v, want the 'revisi' prefix", created.SearchPrefixes)
	}
	if !slices.Contains(created.SearchPrefixes, "ana") {
		t.Errorf("SearchPrefixes = %v, want the 'ana' prefix", created.SearchPrefixes)
	}
}

func TestCreateRejectsInvertedRange(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	input := newAppointment()
	input.EndAt = input.StartAt

	_, err := repo.Create(context.Background(), input)
	if !apperrors.IsCode(err, "INVALID_TIME_RANGE") {
		t.Fatalf("error = %v, want INVALID_TIME_RANGE", err)
	}
}

func TestCreateRejectsOverlap(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	if _, err := repo.Create(ctx, newAppointment()); err != nil {
		t.Fatalf("first create: %v", err)
	}

	overlapping := newAppointment()
	overlapping.StartAt = dayAt(1, 10) + minutes(30)
	overlapping.EndAt = dayAt(1, 11) + minutes(30)

	_, err := repo.Create(ctx, overlapping)
	if !apperrors.IsCode(err, "APPOINTMENT_OVERLAP") {
		t.Fatalf("error = %v, want APPOINTMENT_OVERLAP", err)
	}
}

func TestCreateAllowsTouchingRanges(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	if _, err := repo.Create(ctx, newAppointment()); err != nil {
		t.Fatalf("first create: %v", err)
	}

	touching := newAppointment()
	touching.StartAt = dayAt(1, 11)
	touching.EndAt = dayAt(1, 12)

	if _, err := repo.Create(ctx, touching); err != nil {
		t.Fatalf("touching ranges must not overlap: %v", err)
	}
}

func TestCancelledAppointmentDoesNotBlockSlot(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	first, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}
	if _, err := repo.ChangeStatus(ctx, first.ID, models.StatusCancelled, nil); err != nil {
		t.Fatalf("cancel: %v", err)
	}

	replacement := newAppointment()
	replacement.StartAt = dayAt(1, 10) + minutes(30)
	replacement.EndAt = dayAt(1, 11) + minutes(30)

	if _, err := repo.Create(ctx, replacement); err != nil {
		t.Fatalf("a cancelled appointment must not block the slot: %v", err)
	}
}

func TestRecurringSeriesBlocksOccurrence(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	rule := "FREQ=DAILY;COUNT=5"
	series := newAppointment()
	series.RRule = &rule
	series.StartAt = dayAt(1, 10)
	series.EndAt = dayAt(1, 11)

	if _, err := repo.Create(ctx, series); err != nil {
		t.Fatalf("create series: %v", err)
	}

	candidate := newAppointment()
	candidate.StartAt = dayAt(3, 10) + minutes(15)
	candidate.EndAt = dayAt(3, 11) + minutes(15)

	_, err := repo.Create(ctx, candidate)
	if !apperrors.IsCode(err, "APPOINTMENT_OVERLAP") {
		t.Fatalf("error = %v, want APPOINTMENT_OVERLAP", err)
	}
}

func TestUpdateOnlyWritesProvidedFields(t *testing.T) {
	fake := newFakeDataSource()
	repo := appointments.New(fake)
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	notes := "Llamar antes"
	updated, err := repo.Update(ctx, created.ID, models.UpdateAppointment{
		Notes: opt.Some(&notes),
	})
	if err != nil {
		t.Fatalf("update: %v", err)
	}

	if updated.Notes == nil || *updated.Notes != notes {
		t.Fatalf("Notes = %v, want %q", updated.Notes, notes)
	}
	if updated.Reason != created.Reason {
		t.Errorf("untouched Reason changed to %q", updated.Reason)
	}
	if updated.ClientName != created.ClientName {
		t.Errorf("untouched ClientName changed to %q", updated.ClientName)
	}

	if _, ok := fake.lastUpdate["reason"]; ok {
		t.Error("the $set document must not contain untouched fields")
	}
	if _, ok := fake.lastUpdate["notes"]; !ok {
		t.Error("the $set document must contain notes")
	}
	for _, key := range []string{"searchPrefixes", "updatedAt"} {
		if _, ok := fake.lastUpdate[key]; !ok {
			t.Errorf("the $set document must contain %q", key)
		}
	}
	if len(fake.lastUpdate) != 3 {
		t.Errorf("$set has %d keys, want 3: %v", len(fake.lastUpdate), fake.lastUpdate)
	}
}

func TestUpdateWithoutFieldsDoesNotCallDataSource(t *testing.T) {
	fake := newFakeDataSource()
	repo := appointments.New(fake)
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	returned, err := repo.Update(ctx, created.ID, models.UpdateAppointment{})
	if err != nil {
		t.Fatalf("update: %v", err)
	}
	if returned == nil || returned.ID != created.ID {
		t.Fatal("an empty update must return the current document")
	}
	if fake.updateCalls != 0 {
		t.Fatalf("updateCalls = %d, want 0", fake.updateCalls)
	}
}

func TestUpdateUnknownAppointmentReturnsNil(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	status := models.StatusConfirmed

	updated, err := repo.Update(context.Background(), "missing", models.UpdateAppointment{
		Status: opt.Some(status),
	})
	if err != nil {
		t.Fatalf("update: %v", err)
	}
	if updated != nil {
		t.Fatalf("updated = %v, want nil", updated)
	}
}

func TestUpdateRejectsTerminalStatus(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}
	if _, err := repo.ChangeStatus(ctx, created.ID, models.StatusConfirmed, nil); err != nil {
		t.Fatalf("confirm: %v", err)
	}
	if _, err := repo.ChangeStatus(ctx, created.ID, models.StatusCompleted, nil); err != nil {
		t.Fatalf("complete: %v", err)
	}

	_, err = repo.ChangeStatus(ctx, created.ID, models.StatusConfirmed, nil)
	if !apperrors.IsCode(err, "TERMINAL_STATUS") {
		t.Fatalf("error = %v, want TERMINAL_STATUS", err)
	}
}

func TestUpdateConfirmingSetsConfirmedAt(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	updated, err := repo.ChangeStatus(ctx, created.ID, models.StatusConfirmed, nil)
	if err != nil {
		t.Fatalf("confirm: %v", err)
	}
	if updated.ConfirmedAt == nil || *updated.ConfirmedAt <= 0 {
		t.Fatalf("ConfirmedAt = %v, want a timestamp", updated.ConfirmedAt)
	}
}

func TestUpdateCancellingStoresReason(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	reason := "Cliente canceló"
	updated, err := repo.ChangeStatus(ctx, created.ID, models.StatusCancelled, &reason)
	if err != nil {
		t.Fatalf("cancel: %v", err)
	}
	if updated.CancelledReason == nil || *updated.CancelledReason != reason {
		t.Fatalf("CancelledReason = %v", updated.CancelledReason)
	}
}

func TestUpdateSlotExcludesItself(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	updated, err := repo.Update(ctx, created.ID, models.UpdateAppointment{
		StartAt: opt.Some(dayAt(1, 10) + minutes(30)),
		EndAt:   opt.Some(dayAt(1, 11) + minutes(30)),
	})
	if err != nil {
		t.Fatalf("moving an appointment must not overlap itself: %v", err)
	}
	if updated.StartAt != dayAt(1, 10)+minutes(30) {
		t.Fatalf("StartAt = %d", updated.StartAt)
	}
}

func TestUpdateSlotRejectsForeignOverlap(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	first, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create first: %v", err)
	}

	other := newAppointment()
	other.StartAt = dayAt(1, 12)
	other.EndAt = dayAt(1, 13)
	if _, err := repo.Create(ctx, other); err != nil {
		t.Fatalf("create second: %v", err)
	}

	_, err = repo.Update(ctx, first.ID, models.UpdateAppointment{
		StartAt: opt.Some(dayAt(1, 12) + minutes(30)),
		EndAt:   opt.Some(dayAt(1, 13) + minutes(30)),
	})
	if !apperrors.IsCode(err, "APPOINTMENT_OVERLAP") {
		t.Fatalf("error = %v, want APPOINTMENT_OVERLAP", err)
	}
}

func TestUpdateRevalidatesTimeRange(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	_, err = repo.Update(ctx, created.ID, models.UpdateAppointment{
		EndAt: opt.Some(created.StartAt),
	})
	if !apperrors.IsCode(err, "INVALID_TIME_RANGE") {
		t.Fatalf("error = %v, want INVALID_TIME_RANGE", err)
	}
}

func TestInRangeExpandsRecurrence(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	rule := "FREQ=DAILY;COUNT=3"
	input := newAppointment()
	input.RRule = &rule
	input.StartAt = dayAt(1, 9)
	input.EndAt = dayAt(1, 10)

	created, err := repo.Create(ctx, input)
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	result, err := repo.InRange(ctx, appointments.RangeParams{
		StartMs:          dayAt(1, 0),
		EndMs:            dayAt(5, 0),
		ExpandRecurrence: true,
	})
	if err != nil {
		t.Fatalf("InRange: %v", err)
	}
	if len(result) != 3 {
		t.Fatalf("len(result) = %d, want 3", len(result))
	}

	wantStarts := []int64{dayAt(1, 9), dayAt(2, 9), dayAt(3, 9)}
	gotStarts := make([]int64, 0, len(result))
	for _, occurrence := range result {
		gotStarts = append(gotStarts, occurrence.StartAt)
		if occurrence.OriginalStartAt == nil || *occurrence.OriginalStartAt != created.StartAt {
			t.Errorf("OriginalStartAt = %v", occurrence.OriginalStartAt)
		}
		if occurrence.RecurrenceSeriesID == nil || *occurrence.RecurrenceSeriesID != created.ID {
			t.Errorf("RecurrenceSeriesID = %v, want %q", occurrence.RecurrenceSeriesID, created.ID)
		}
		if occurrence.EndAt-occurrence.StartAt != minutes(60) {
			t.Errorf("duration = %d, want 60m", occurrence.EndAt-occurrence.StartAt)
		}
	}
	if !slices.Equal(gotStarts, wantStarts) {
		t.Fatalf("starts = %v, want %v", gotStarts, wantStarts)
	}
}

func TestInRangeWithoutExpansionReturnsSeriesOnce(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	rule := "FREQ=DAILY;COUNT=3"
	input := newAppointment()
	input.RRule = &rule
	input.StartAt = dayAt(1, 9)
	input.EndAt = dayAt(1, 10)
	if _, err := repo.Create(ctx, input); err != nil {
		t.Fatalf("create: %v", err)
	}

	result, err := repo.InRange(ctx, appointments.RangeParams{
		StartMs: dayAt(1, 0),
		EndMs:   dayAt(5, 0),
	})
	if err != nil {
		t.Fatalf("InRange: %v", err)
	}
	if len(result) != 1 {
		t.Fatalf("len(result) = %d, want 1", len(result))
	}
}

func TestInRangeSkipsAppointmentsOutsideWindow(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	input := newAppointment()
	input.StartAt = dayAt(10, 10)
	input.EndAt = dayAt(10, 11)
	if _, err := repo.Create(ctx, input); err != nil {
		t.Fatalf("create: %v", err)
	}

	result, err := repo.InRange(ctx, appointments.RangeParams{
		StartMs: dayAt(1, 0),
		EndMs:   dayAt(2, 0),
	})
	if err != nil {
		t.Fatalf("InRange: %v", err)
	}
	if len(result) != 0 {
		t.Fatalf("len(result) = %d, want 0", len(result))
	}
}

func TestDeleteIsSoft(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newAppointment())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	deleted, err := repo.Delete(ctx, created.ID)
	if err != nil {
		t.Fatalf("delete: %v", err)
	}
	if deleted == nil || !deleted.IsDeleted {
		t.Fatalf("deleted = %v, want IsDeleted", deleted)
	}
	if deleted.UpdatedAt == nil {
		t.Error("UpdatedAt must be set on soft delete")
	}

	found, err := repo.GetByID(ctx, created.ID)
	if err != nil {
		t.Fatalf("get after delete: %v", err)
	}
	if found != nil {
		t.Fatal("a soft-deleted appointment must not be readable")
	}
}

func TestCreateRejectsUnknownStatus(t *testing.T) {
	repo := appointments.New(newFakeDataSource())
	input := newAppointment()
	input.Status = "pending"

	_, err := repo.Create(context.Background(), input)
	if !apperrors.IsCode(err, "VALIDATION_ERROR") {
		t.Fatalf("error = %v, want VALIDATION_ERROR", err)
	}
}

// fakeDataSource is an in-memory DataSource. The Update method applies the
// $set document through BSON so the tests exercise the same encoding the real
// driver would use.
type fakeDataSource struct {
	mu          sync.Mutex
	items       map[string]models.AppointmentInDb
	order       []string
	lastUpdate  map[string]any
	updateCalls int
}

func newFakeDataSource() *fakeDataSource {
	return &fakeDataSource{items: make(map[string]models.AppointmentInDb)}
}

func (f *fakeDataSource) Create(
	_ context.Context,
	appointment models.AppointmentInDb,
) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.items[appointment.ID] = appointment
	f.order = append(f.order, appointment.ID)
	return nil
}

func (f *fakeDataSource) All(
	_ context.Context,
) ([]models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	return f.activeLocked(), nil
}

func (f *fakeDataSource) ByID(
	_ context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	item, ok := f.items[appointmentID]
	if !ok || item.IsDeleted {
		return nil, nil
	}
	return &item, nil
}

func (f *fakeDataSource) ForOverlap(
	_ context.Context,
	startMs int64,
	endMs int64,
	assignedUserID string,
) ([]models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	var result []models.AppointmentInDb
	for _, item := range f.activeLocked() {
		if item.AssignedUserID != assignedUserID {
			continue
		}
		if item.Status != models.StatusScheduled &&
			item.Status != models.StatusConfirmed {
			continue
		}
		nonRecurring := item.StartAt < endMs && item.EndAt > startMs
		recurring := item.RRule != nil && item.StartAt <= endMs
		if nonRecurring || recurring {
			result = append(result, item)
		}
	}
	return result, nil
}

func (f *fakeDataSource) InRange(
	_ context.Context,
	startMs int64,
	endMs int64,
	assignedUserID *string,
	status *string,
	_ *string,
) ([]models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	var result []models.AppointmentInDb
	for _, item := range f.activeLocked() {
		if assignedUserID != nil && item.AssignedUserID != *assignedUserID {
			continue
		}
		if status != nil && string(item.Status) != *status {
			continue
		}
		nonRecurring := item.StartAt < endMs && item.EndAt > startMs
		recurring := item.RRule != nil && item.StartAt <= endMs
		if nonRecurring || recurring {
			result = append(result, item)
		}
	}
	return result, nil
}

func (f *fakeDataSource) Search(
	_ context.Context,
	_ string,
) ([]models.AppointmentInDb, error) {
	return nil, nil
}

func (f *fakeDataSource) Update(
	_ context.Context,
	appointmentID string,
	fields map[string]any,
) (*models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	item, ok := f.items[appointmentID]
	if !ok || item.IsDeleted {
		return nil, nil
	}

	raw, err := bson.Marshal(item)
	if err != nil {
		return nil, err
	}
	var stored bson.M
	if err := bson.Unmarshal(raw, &stored); err != nil {
		return nil, err
	}
	for key, value := range fields {
		stored[key] = value
	}
	updatedRaw, err := bson.Marshal(stored)
	if err != nil {
		return nil, err
	}
	var updated models.AppointmentInDb
	if err := bson.Unmarshal(updatedRaw, &updated); err != nil {
		return nil, err
	}

	f.items[appointmentID] = updated
	f.lastUpdate = make(map[string]any, len(fields))
	for key, value := range fields {
		f.lastUpdate[key] = value
	}
	f.updateCalls++
	return &updated, nil
}

func (f *fakeDataSource) SoftDelete(
	_ context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	item, ok := f.items[appointmentID]
	if !ok || item.IsDeleted {
		return nil, nil
	}
	item.IsDeleted = true
	item.UpdatedAt = opt.Ptr(int64(999))
	f.items[appointmentID] = item
	return &item, nil
}

func (f *fakeDataSource) activeLocked() []models.AppointmentInDb {
	result := make([]models.AppointmentInDb, 0, len(f.order))
	for _, id := range f.order {
		item := f.items[id]
		if !item.IsDeleted {
			result = append(result, item)
		}
	}
	return result
}
