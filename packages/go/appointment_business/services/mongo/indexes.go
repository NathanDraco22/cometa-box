package mongo

import (
	"context"

	"go.mongodb.org/mongo-driver/v2/bson"
	"go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"
)

// EnsureIndexes creates the indexes of every collection for a tenant.
func (s *Service) EnsureIndexes(ctx context.Context, nickname string) error {
	if err := s.EnsureAppointmentIndexes(ctx, nickname); err != nil {
		return err
	}
	return s.EnsureClientIndexes(ctx, nickname)
}

// EnsureAppointmentIndexes mirrors the Python AppointmentsCollection indexes.
func (s *Service) EnsureAppointmentIndexes(
	ctx context.Context,
	nickname string,
) error {
	collection, err := s.CollectionFor(ctx, appointmentsCollectionName, nickname)
	if err != nil {
		return err
	}

	indexes := []mongo.IndexModel{
		{
			Keys:    bson.D{{Key: "id", Value: 1}},
			Options: options.Index().SetUnique(true).SetName("ux_appointments_id"),
		},
		{
			Keys: bson.D{
				{Key: "assignedUserId", Value: 1},
				{Key: "startAt", Value: 1},
				{Key: "endAt", Value: 1},
			},
			Options: options.Index().SetName("ix_appointments_assignee_range"),
		},
		{
			Keys: bson.D{
				{Key: "clientId", Value: 1},
				{Key: "startAt", Value: 1},
			},
			Options: options.Index().SetName("ix_appointments_client_range"),
		},
		{
			Keys:    bson.D{{Key: "startAt", Value: 1}},
			Options: options.Index().SetName("ix_appointments_start_at"),
		},
		{
			Keys:    bson.D{{Key: "status", Value: 1}},
			Options: options.Index().SetName("ix_appointments_status"),
		},
		{
			Keys: bson.D{{Key: "recurrenceSeriesId", Value: 1}},
			Options: options.Index().
				SetName("ix_appointments_recurrence_series").
				SetPartialFilterExpression(
					bson.M{"recurrenceSeriesId": bson.M{"$type": "string"}},
				),
		},
		{
			Keys: bson.D{
				{Key: "title", Value: "text"},
				{Key: "reason", Value: "text"},
				{Key: "clientName", Value: "text"},
				{Key: "clientPhone", Value: "text"},
				{Key: "searchPrefixes", Value: "text"},
			},
			Options: options.Index().
				SetName("tx_appointments_search").
				SetDefaultLanguage("spanish").
				SetWeights(bson.M{
					"title":          10,
					"reason":         8,
					"clientName":     8,
					"clientPhone":    6,
					"searchPrefixes": 5,
				}),
		},
	}

	_, err = collection.Indexes().CreateMany(ctx, indexes)
	return err
}

// EnsureClientIndexes mirrors the Python ClientsCollection indexes.
func (s *Service) EnsureClientIndexes(
	ctx context.Context,
	nickname string,
) error {
	collection, err := s.CollectionFor(ctx, clientsCollectionName, nickname)
	if err != nil {
		return err
	}

	indexes := []mongo.IndexModel{
		{
			Keys:    bson.D{{Key: "id", Value: 1}},
			Options: options.Index().SetUnique(true).SetName("ux_clients_id"),
		},
		{
			Keys:    bson.D{{Key: "phone", Value: 1}},
			Options: options.Index().SetName("ix_clients_phone"),
		},
		{
			Keys: bson.D{{Key: "email", Value: 1}},
			Options: options.Index().
				SetName("ix_clients_email").
				SetPartialFilterExpression(
					bson.M{"email": bson.M{"$type": "string"}},
				),
		},
		{
			Keys: bson.D{
				{Key: "fullName", Value: "text"},
				{Key: "phone", Value: "text"},
				{Key: "searchPrefixes", Value: "text"},
			},
			Options: options.Index().
				SetName("tx_clients_search").
				SetDefaultLanguage("spanish").
				SetWeights(bson.M{
					"fullName":       10,
					"phone":          8,
					"searchPrefixes": 5,
				}),
		},
	}

	_, err = collection.Indexes().CreateMany(ctx, indexes)
	return err
}
