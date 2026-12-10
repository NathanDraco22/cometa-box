package mongo

import (
	"context"

	"go.mongodb.org/mongo-driver/v2/bson"
	"go.mongodb.org/mongo-driver/v2/mongo/options"

	"appointment_business/models"
	"appointment_business/tools"
)

const clientsCollectionName = "Clients"

// ClientsCollection exposes the raw MongoDB operations for clients.
type ClientsCollection struct {
	service *Service
}

// Clients returns the clients collection accessor.
func Clients() *ClientsCollection {
	return &ClientsCollection{service: Get()}
}

// Create inserts a whole document.
func (c *ClientsCollection) Create(
	ctx context.Context,
	client models.ClientInDb,
) error {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return err
	}
	_, err = collection.InsertOne(ctx, client)
	return err
}

// All returns every non-deleted client.
func (c *ClientsCollection) All(
	ctx context.Context,
) ([]models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return nil, err
	}
	cursor, err := collection.Find(ctx, bson.M{"isDeleted": bson.M{"$ne": true}})
	if err != nil {
		return nil, err
	}
	var result []models.ClientInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// ByID returns one non-deleted client or nil.
func (c *ClientsCollection) ByID(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return nil, err
	}
	var client models.ClientInDb
	found, err := decodeOne(
		collection.FindOne(
			ctx,
			bson.M{"id": clientID, "isDeleted": bson.M{"$ne": true}},
		),
		&client,
	)
	if err != nil || !found {
		return nil, err
	}
	return &client, nil
}

// ByPhone returns one non-deleted client with the phone, or nil.
func (c *ClientsCollection) ByPhone(
	ctx context.Context,
	phone string,
) (*models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return nil, err
	}
	var client models.ClientInDb
	found, err := decodeOne(
		collection.FindOne(
			ctx,
			bson.M{"phone": phone, "isDeleted": bson.M{"$ne": true}},
		),
		&client,
	)
	if err != nil || !found {
		return nil, err
	}
	return &client, nil
}

// Search runs the text index over the non-deleted clients.
func (c *ClientsCollection) Search(
	ctx context.Context,
	query string,
) ([]models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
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
	var result []models.ClientInDb
	if err := cursor.All(ctx, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// Update applies the provided fields with $set and returns the updated
// document, or nil when it does not exist.
func (c *ClientsCollection) Update(
	ctx context.Context,
	clientID string,
	fields map[string]any,
) (*models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return nil, err
	}
	var client models.ClientInDb
	found, err := decodeOne(
		collection.FindOneAndUpdate(
			ctx,
			bson.M{"id": clientID, "isDeleted": bson.M{"$ne": true}},
			bson.M{"$set": fields},
			options.FindOneAndUpdate().SetReturnDocument(options.After),
		),
		&client,
	)
	if err != nil || !found {
		return nil, err
	}
	return &client, nil
}

// SoftDelete marks the document as deleted and returns it.
func (c *ClientsCollection) SoftDelete(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	collection, err := c.service.Collection(ctx, clientsCollectionName)
	if err != nil {
		return nil, err
	}
	var client models.ClientInDb
	found, err := decodeOne(
		collection.FindOneAndUpdate(
			ctx,
			bson.M{"id": clientID, "isDeleted": bson.M{"$ne": true}},
			bson.M{"$set": bson.M{
				"isDeleted": true,
				"updatedAt": tools.NowMs(),
			}},
			options.FindOneAndUpdate().SetReturnDocument(options.After),
		),
		&client,
	)
	if err != nil || !found {
		return nil, err
	}
	return &client, nil
}
