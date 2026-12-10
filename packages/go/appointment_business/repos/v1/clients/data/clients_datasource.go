package data

import (
	"context"

	"appointment_business/models"
	"appointment_business/services/mongo"
)

// ClientsDataSource talks to the Clients collection.
type ClientsDataSource struct {
	collection *mongo.ClientsCollection
}

// NewClientsDataSource builds the default MongoDB-backed data source.
func NewClientsDataSource() *ClientsDataSource {
	return &ClientsDataSource{collection: mongo.Clients()}
}

// Create inserts a document.
func (d *ClientsDataSource) Create(
	ctx context.Context,
	client models.ClientInDb,
) error {
	return d.collection.Create(ctx, client)
}

// All returns every non-deleted client.
func (d *ClientsDataSource) All(
	ctx context.Context,
) ([]models.ClientInDb, error) {
	return d.collection.All(ctx)
}

// ByID returns one client or nil.
func (d *ClientsDataSource) ByID(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	return d.collection.ByID(ctx, clientID)
}

// ByPhone returns one client with the given phone or nil.
func (d *ClientsDataSource) ByPhone(
	ctx context.Context,
	phone string,
) (*models.ClientInDb, error) {
	return d.collection.ByPhone(ctx, phone)
}

// Search runs the text index.
func (d *ClientsDataSource) Search(
	ctx context.Context,
	query string,
) ([]models.ClientInDb, error) {
	return d.collection.Search(ctx, query)
}

// Update applies a $set document.
func (d *ClientsDataSource) Update(
	ctx context.Context,
	clientID string,
	fields map[string]any,
) (*models.ClientInDb, error) {
	return d.collection.Update(ctx, clientID, fields)
}

// SoftDelete marks the document as deleted.
func (d *ClientsDataSource) SoftDelete(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	return d.collection.SoftDelete(ctx, clientID)
}
