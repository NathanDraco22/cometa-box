// Package data converts repository calls into collection calls. It is a thin
// layer on purpose: it keeps the Onion boundaries of the Python package and is
// the seam the repository tests replace with a fake.
package data

import (
	"context"

	"appointment_business/models"
	"appointment_business/services/mongo"
)

// AppointmentsDataSource talks to the Appointments collection.
type AppointmentsDataSource struct {
	collection *mongo.AppointmentsCollection
}

// NewAppointmentsDataSource builds the default MongoDB-backed data source.
func NewAppointmentsDataSource() *AppointmentsDataSource {
	return &AppointmentsDataSource{collection: mongo.Appointments()}
}

// Create inserts a document.
func (d *AppointmentsDataSource) Create(
	ctx context.Context,
	appointment models.AppointmentInDb,
) error {
	return d.collection.Create(ctx, appointment)
}

// All returns every non-deleted appointment.
func (d *AppointmentsDataSource) All(
	ctx context.Context,
) ([]models.AppointmentInDb, error) {
	return d.collection.All(ctx)
}

// ByID returns one appointment or nil.
func (d *AppointmentsDataSource) ByID(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	return d.collection.ByID(ctx, appointmentID)
}

// ForOverlap returns the candidates for the overlap calculation.
func (d *AppointmentsDataSource) ForOverlap(
	ctx context.Context,
	startMs int64,
	endMs int64,
	assignedUserID string,
) ([]models.AppointmentInDb, error) {
	return d.collection.ForOverlap(ctx, startMs, endMs, assignedUserID)
}

// InRange returns the candidates inside a range.
func (d *AppointmentsDataSource) InRange(
	ctx context.Context,
	startMs int64,
	endMs int64,
	assignedUserID *string,
	status *string,
	search *string,
) ([]models.AppointmentInDb, error) {
	return d.collection.InRange(ctx, mongo.RangeFilter{
		StartMs:        startMs,
		EndMs:          endMs,
		AssignedUserID: assignedUserID,
		Status:         status,
		Search:         search,
	})
}

// Search runs the text index.
func (d *AppointmentsDataSource) Search(
	ctx context.Context,
	query string,
) ([]models.AppointmentInDb, error) {
	return d.collection.Search(ctx, query)
}

// Update applies a $set document.
func (d *AppointmentsDataSource) Update(
	ctx context.Context,
	appointmentID string,
	fields map[string]any,
) (*models.AppointmentInDb, error) {
	return d.collection.Update(ctx, appointmentID, fields)
}

// SoftDelete marks the document as deleted.
func (d *AppointmentsDataSource) SoftDelete(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	return d.collection.SoftDelete(ctx, appointmentID)
}
