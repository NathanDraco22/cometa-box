// Package clients holds the client repository.
package clients

import (
	"context"

	"appointment_business/models"
	"appointment_business/tools"
)

// DataSource is the port the repository depends on.
type DataSource interface {
	Create(ctx context.Context, client models.ClientInDb) error
	All(ctx context.Context) ([]models.ClientInDb, error)
	ByID(ctx context.Context, clientID string) (*models.ClientInDb, error)
	ByPhone(ctx context.Context, phone string) (*models.ClientInDb, error)
	Search(ctx context.Context, query string) ([]models.ClientInDb, error)
	Update(
		ctx context.Context,
		clientID string,
		fields map[string]any,
	) (*models.ClientInDb, error)
	SoftDelete(
		ctx context.Context,
		clientID string,
	) (*models.ClientInDb, error)
}

// Repository coordinates the client rules.
type Repository struct {
	ds DataSource
}

// New builds a repository over a data source.
func New(ds DataSource) *Repository {
	return &Repository{ds: ds}
}

// Create validates and inserts a new client.
func (r *Repository) Create(
	ctx context.Context,
	input models.CreateClient,
) (models.ClientInDb, error) {
	if err := input.Validate(); err != nil {
		return models.ClientInDb{}, err
	}

	document := models.ClientInDb{
		BaseClient:     input,
		ID:             tools.NewUUID(),
		SearchPrefixes: buildSearchPrefixes(input),
		CreatedAt:      tools.NowMs(),
	}
	if err := r.ds.Create(ctx, document); err != nil {
		return models.ClientInDb{}, err
	}
	return document, nil
}

// All returns every non-deleted client.
func (r *Repository) All(ctx context.Context) ([]models.ClientInDb, error) {
	return r.ds.All(ctx)
}

// GetByID returns one client or nil.
func (r *Repository) GetByID(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	return r.ds.ByID(ctx, clientID)
}

// GetByPhone returns one client with the phone or nil.
func (r *Repository) GetByPhone(
	ctx context.Context,
	phone string,
) (*models.ClientInDb, error) {
	return r.ds.ByPhone(ctx, phone)
}

// Search runs the text index.
func (r *Repository) Search(
	ctx context.Context,
	query string,
) ([]models.ClientInDb, error) {
	return r.ds.Search(ctx, query)
}

// List returns clients with optional text search and offset/limit pagination.
func (r *Repository) List(
	ctx context.Context,
	search *string,
	limit *int,
	offset int,
) ([]models.ClientInDb, error) {
	var (
		clients []models.ClientInDb
		err     error
	)

	if search != nil && *search != "" {
		clients, err = r.ds.Search(ctx, *search)
	} else {
		clients, err = r.ds.All(ctx)
	}
	if err != nil {
		return nil, err
	}

	if offset > 0 {
		if offset >= len(clients) {
			clients = nil
		} else {
			clients = clients[offset:]
		}
	}
	if limit != nil && *limit >= 0 && *limit < len(clients) {
		clients = clients[:*limit]
	}

	return clients, nil
}

// Update applies a partial update and rebuilds searchPrefixes.
func (r *Repository) Update(
	ctx context.Context,
	clientID string,
	update models.UpdateClient,
) (*models.ClientInDb, error) {
	fields := update.Fields()
	if len(fields) == 0 {
		return r.GetByID(ctx, clientID)
	}

	existing, err := r.GetByID(ctx, clientID)
	if err != nil {
		return nil, err
	}
	if existing == nil {
		return nil, nil
	}

	merged := *existing
	update.ApplyTo(&merged.BaseClient)

	fields["searchPrefixes"] = buildSearchPrefixes(merged.BaseClient)
	fields["updatedAt"] = tools.NowMs()

	return r.ds.Update(ctx, clientID, fields)
}

// Delete performs a soft delete.
func (r *Repository) Delete(
	ctx context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	return r.ds.SoftDelete(ctx, clientID)
}

func buildSearchPrefixes(client models.BaseClient) []string {
	return tools.GeneratePrefixes(
		client.FullName,
		client.Phone,
		tools.Deref(client.Email),
	)
}
