// Package mongo owns the MongoDB client, the per-tenant collection cache and
// the collection queries for every entity.
//
// It replaces the Python MongoService + BaseMongoCollection pair. The tenant is
// read from the context on every resolution, so a single process can serve
// several databases safely.
package mongo

import (
	"context"
	"os"
	"sync"

	mg "go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"

	"appointment_business/core/tenant"
)

// Service is the process-wide MongoDB access point. Construct it with Get().
type Service struct {
	mu     sync.Mutex
	client *mg.Client
	cache  map[string]*mg.Collection
}

var defaultService = &Service{cache: make(map[string]*mg.Collection)}

// Get returns the process-wide service.
func Get() *Service {
	return defaultService
}

func connectionURI() string {
	if uri := os.Getenv("MONGODB_URI"); uri != "" {
		return uri
	}
	if uri := os.Getenv("MONGO_URL"); uri != "" {
		return uri
	}
	return "mongodb://localhost:27017"
}

// Client lazily connects and returns the shared client.
//
// mongo.Connect does not contact the server, so this does not fail when MongoDB
// is down; the first operation reports the connection error.
func (s *Service) Client() (*mg.Client, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	if s.client != nil {
		return s.client, nil
	}
	client, err := mg.Connect(options.Client().ApplyURI(connectionURI()))
	if err != nil {
		return nil, err
	}
	s.client = client
	return client, nil
}

// Database resolves the database for the current context.
func (s *Service) Database(ctx context.Context, nickname string) (*mg.Database, error) {
	client, err := s.Client()
	if err != nil {
		return nil, err
	}
	return client.Database(tenant.ResolveDatabase(ctx, nickname)), nil
}

// Collection returns a cached collection handle for the current tenant.
func (s *Service) Collection(ctx context.Context, name string) (*mg.Collection, error) {
	return s.CollectionFor(ctx, name, "")
}

// CollectionFor returns a cached collection handle for an explicit tenant.
// Passing nickname is how provisioning/index creation targets a database
// without depending on the caller's context.
func (s *Service) CollectionFor(
	ctx context.Context,
	name string,
	nickname string,
) (*mg.Collection, error) {
	databaseName := tenant.ResolveDatabase(ctx, nickname)
	key := databaseName + "." + name

	s.mu.Lock()
	if cached, ok := s.cache[key]; ok {
		s.mu.Unlock()
		return cached, nil
	}
	s.mu.Unlock()

	// Client() takes the same mutex, so it must be called outside the lock.
	client, err := s.Client()
	if err != nil {
		return nil, err
	}
	resolved := client.Database(databaseName).Collection(name)

	s.mu.Lock()
	defer s.mu.Unlock()
	if cached, ok := s.cache[key]; ok {
		return cached, nil
	}
	s.cache[key] = resolved
	return resolved, nil
}

// Close disconnects the client and clears the cache.
func (s *Service) Close(ctx context.Context) error {
	s.mu.Lock()
	client := s.client
	s.client = nil
	s.cache = make(map[string]*mg.Collection)
	s.mu.Unlock()

	if client == nil {
		return nil
	}
	return client.Disconnect(ctx)
}
