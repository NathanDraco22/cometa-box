package mongo

import (
	"context"
	"errors"

	"go.mongodb.org/mongo-driver/v2/bson"
	bmongo "go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"

	"appointment_business/models"
	"appointment_business/tools"
)

const appointmentsCollectionName = "Appointments"

// AppointmentsCollection exposes the raw MongoDB operations for appointments.
type AppointmentsCollection struct {
	service *Service
}

// Appointments returns the appointments collection accessor.
func Appointments() *AppointmentsCollection {
	return &AppointmentsCollection{service: Get()}
}

// RangeFilter is the query for fetch-appointments-in-range.
type RangeFilter struct {
	StartMs        int64
	EndMs          int64
	AssignedUserID *string
	Status         *string
	Search         *string
}

// Create inserts a whole document.
func (c *AppointmentsCollection) Create(
	ctx context.Context,
	appointment models.AppointmentInDb,
) error {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return err
	}
	_, err = collection.InsertOne(ctx, appointment)
	return err
}

// All returns every non-deleted appointment.
func (c *AppointmentsCollection) All(
	ctx context.Context,
) ([]models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}
	cursor, err := collection.Find(ctx, bson.M{"isDeleted": bson.M{"$ne": true}})
	if err != nil {
		return nil, err
	}
	var result []models.AppointmentInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// ByID returns one non-deleted appointment or nil.
func (c *AppointmentsCollection) ByID(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}
	var appointment models.AppointmentInDb
	found, err := decodeOne(
		collection.FindOne(
			ctx,
			bson.M{"id": appointmentID, "isDeleted": bson.M{"$ne": true}},
		),
		&appointment,
	)
	if err != nil || !found {
		return nil, err
	}
	return &appointment, nil
}

// ForOverlap returns active appointments of an assignee that may collide with
// the range. Recurring series are always fetched (their occurrences are
// expanded in Go) as long as they start before endMs.
func (c *AppointmentsCollection) ForOverlap(
	ctx context.Context,
	startMs int64,
	endMs int64,
	assignedUserID string,
) ([]models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}

	filter := bson.M{
		"isDeleted":      bson.M{"$ne": true},
		"assignedUserId": assignedUserID,
		"status":         bson.M{"$in": bson.A{"scheduled", "confirmed"}},
		"$or": bson.A{
			bson.M{
				"startAt": bson.M{"$lt": endMs},
				"endAt":   bson.M{"$gt": startMs},
			},
			bson.M{
				"rrule":   bson.M{"$type": "string"},
				"startAt": bson.M{"$lte": endMs},
			},
		},
	}

	cursor, err := collection.Find(ctx, filter)
	if err != nil {
		return nil, err
	}
	var result []models.AppointmentInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// InRange returns appointments that may intersect the given window.
func (c *AppointmentsCollection) InRange(
	ctx context.Context,
	filter RangeFilter,
) ([]models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}

	query := rangeQuery(filter)

	if filter.Search != nil && *filter.Search != "" {
		pipeline := bson.A{
			bson.M{"$match": bson.M{"$text": bson.M{"$search": *filter.Search}}},
			bson.M{"$addFields": bson.M{"score": bson.M{"$meta": "textScore"}}},
			bson.M{"$match": query},
			bson.M{"$sort": bson.M{"score": -1}},
		}
		cursor, err := collection.Aggregate(ctx, pipeline)
		if err != nil {
			return nil, err
		}
		var result []models.AppointmentInDb
		if err := cursor.All(ctx, &result); err != nil {
			return nil, err
		}
		return result, nil
	}

	cursor, err := collection.Find(ctx, query)
	if err != nil {
		return nil, err
	}
	var result []models.AppointmentInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// Search runs the text index over the non-deleted appointments.
func (c *AppointmentsCollection) Search(
	ctx context.Context,
	query string,
) ([]models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}
	pipeline := bson.A{
		bson.M{"$match": bson.M{"$text": bson.M{"$search": query}}},
		bson.M{"$addFields": bson.M{"score": bson.M{"$meta": "textScore"}}},
		bson.M{"$match": bson.M{"isDeleted": bson.M{"$ne": true}}},
		bson.M{"$sort": bson.M{"score": -1}},
	}
	cursor, err := collection.Aggregate(ctx, pipeline)
	if err != nil {
		return nil, err
	}
	var result []models.AppointmentInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// Update applies the provided fields with $set and returns the updated
// document, or nil when it does not exist.
func (c *AppointmentsCollection) Update(
	ctx context.Context,
	appointmentID string,
	fields map[string]any,
) (*models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}
	var appointment models.AppointmentInDb
	found, err := decodeOne(
		collection.FindOneAndUpdate(
			ctx,
			bson.M{"id": appointmentID, "isDeleted": bson.M{"$ne": true}},
			bson.M{"$set": fields},
			options.FindOneAndUpdate().SetReturnDocument(options.After),
		),
		&appointment,
	)
	if err != nil || !found {
		return nil, err
	}
	return &appointment, nil
}

// SoftDelete marks the document as deleted and returns it.
func (c *AppointmentsCollection) SoftDelete(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	collection, err := c.service.Collection(ctx, appointmentsCollectionName)
	if err != nil {
		return nil, err
	}
	var appointment models.AppointmentInDb
	found, err := decodeOne(
		collection.FindOneAndUpdate(
			ctx,
			bson.M{"id": appointmentID, "isDeleted": bson.M{"$ne": true}},
			bson.M{"$set": bson.M{
				"isDeleted": true,
				"updatedAt": tools.NowMs(),
			}},
			options.FindOneAndUpdate().SetReturnDocument(options.After),
		),
		&appointment,
	)
	if err != nil || !found {
		return nil, err
	}
	return &appointment, nil
}

func rangeQuery(filter RangeFilter) bson.M {
	query := bson.M{
		"isDeleted": bson.M{"$ne": true},
		"$or": bson.A{
			bson.M{
				"startAt": bson.M{"$lt": filter.EndMs},
				"endAt":   bson.M{"$gt": filter.StartMs},
			},
			bson.M{
				"rrule":   bson.M{"$type": "string"},
				"startAt": bson.M{"$lte": filter.EndMs},
			},
		},
	}
	if filter.AssignedUserID != nil {
		query["assignedUserId"] = *filter.AssignedUserID
	}
	if filter.Status != nil {
		query["status"] = *filter.Status
	}
	return query
}

func decodeOne(result *bmongo.SingleResult, target any) (bool, error) {
	if err := result.Decode(target); err != nil {
		if errors.Is(err, bmongo.ErrNoDocuments) {
			return false, nil
		}
		return false, err
	}
	return true, nil
}
