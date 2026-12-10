package clients_test

import (
	"context"
	"slices"
	"sync"
	"testing"

	"appointment_business/core/apperrors"
	"appointment_business/models"
	"appointment_business/opt"
	"appointment_business/repos/v1/clients"
)

func newClient() models.CreateClient {
	return models.CreateClient{
		FullName: "Ana López",
		Phone:    "5551",
	}
}

func TestCreateAssignsIdentityAndPrefixes(t *testing.T) {
	repo := clients.New(newFakeDataSource())

	created, err := repo.Create(context.Background(), newClient())
	if err != nil {
		t.Fatalf("Create: %v", err)
	}

	if created.ID == "" {
		t.Error("ID must be generated")
	}
	if created.CreatedAt <= 0 {
		t.Errorf("CreatedAt = %d", created.CreatedAt)
	}
	if !slices.Contains(created.SearchPrefixes, "ana") {
		t.Errorf("SearchPrefixes = %v, want 'ana'", created.SearchPrefixes)
	}
	if !slices.Contains(created.SearchPrefixes, "5551") {
		t.Errorf("SearchPrefixes = %v, want '5551'", created.SearchPrefixes)
	}
}

func TestCreateRejectsEmptyFullName(t *testing.T) {
	repo := clients.New(newFakeDataSource())
	input := newClient()
	input.FullName = "   "

	_, err := repo.Create(context.Background(), input)
	if !apperrors.IsCode(err, "VALIDATION_ERROR") {
		t.Fatalf("error = %v, want VALIDATION_ERROR", err)
	}
}

func TestListAppliesSearchOffsetAndLimit(t *testing.T) {
	repo := clients.New(newFakeDataSource())
	ctx := context.Background()

	for _, name := range []string{"Ana", "Bruno", "Carla"} {
		input := newClient()
		input.FullName = name
		input.Phone = "555" + name[:1]
		if _, err := repo.Create(ctx, input); err != nil {
			t.Fatalf("create %q: %v", name, err)
		}
	}

	limit := 2
	page, err := repo.List(ctx, nil, &limit, 1)
	if err != nil {
		t.Fatalf("List: %v", err)
	}
	if len(page) != 2 {
		t.Fatalf("len(page) = %d, want 2", len(page))
	}
	if page[0].FullName != "Bruno" || page[1].FullName != "Carla" {
		t.Fatalf("page = %q, %q", page[0].FullName, page[1].FullName)
	}
}

func TestUpdateOnlyWritesProvidedFields(t *testing.T) {
	fake := newFakeDataSource()
	repo := clients.New(fake)
	ctx := context.Background()

	created, err := repo.Create(ctx, newClient())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	email := "ana@example.com"
	updated, err := repo.Update(ctx, created.ID, models.UpdateClient{
		Email: opt.Some(&email),
	})
	if err != nil {
		t.Fatalf("update: %v", err)
	}

	if updated.Email == nil || *updated.Email != email {
		t.Fatalf("Email = %v", updated.Email)
	}
	if updated.FullName != created.FullName {
		t.Errorf("untouched FullName changed to %q", updated.FullName)
	}
	if _, ok := fake.lastUpdate["fullName"]; ok {
		t.Error("the $set document must not contain untouched fields")
	}
	if _, ok := fake.lastUpdate["email"]; !ok {
		t.Error("the $set document must contain email")
	}
	if _, ok := fake.lastUpdate["searchPrefixes"]; !ok {
		t.Error("the $set document must contain searchPrefixes")
	}
	if !slices.Contains(updated.SearchPrefixes, "ana@") {
		t.Errorf("SearchPrefixes = %v, want the new email prefix", updated.SearchPrefixes)
	}
}

func TestUpdateWithoutFieldsDoesNotCallDataSource(t *testing.T) {
	fake := newFakeDataSource()
	repo := clients.New(fake)
	ctx := context.Background()

	created, err := repo.Create(ctx, newClient())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	returned, err := repo.Update(ctx, created.ID, models.UpdateClient{})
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

func TestUpdateCanClearNullableField(t *testing.T) {
	repo := clients.New(newFakeDataSource())
	ctx := context.Background()

	input := newClient()
	notes := "prefiere llamadas"
	input.Notes = &notes
	created, err := repo.Create(ctx, input)
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	updated, err := repo.Update(ctx, created.ID, models.UpdateClient{
		Notes: opt.Some[*string](nil),
	})
	if err != nil {
		t.Fatalf("update: %v", err)
	}
	if updated.Notes != nil {
		t.Fatalf("Notes = %q, want nil", *updated.Notes)
	}
	if updated.FullName != created.FullName {
		t.Error("clearing notes must not touch other fields")
	}
}

func TestGetByPhone(t *testing.T) {
	repo := clients.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newClient())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	found, err := repo.GetByPhone(ctx, created.Phone)
	if err != nil {
		t.Fatalf("GetByPhone: %v", err)
	}
	if found == nil || found.ID != created.ID {
		t.Fatalf("found = %v", found)
	}

	missing, err := repo.GetByPhone(ctx, "0000")
	if err != nil {
		t.Fatalf("GetByPhone: %v", err)
	}
	if missing != nil {
		t.Fatalf("missing = %v, want nil", missing)
	}
}

func TestDeleteIsSoft(t *testing.T) {
	repo := clients.New(newFakeDataSource())
	ctx := context.Background()

	created, err := repo.Create(ctx, newClient())
	if err != nil {
		t.Fatalf("create: %v", err)
	}

	deleted, err := repo.Delete(ctx, created.ID)
	if err != nil {
		t.Fatalf("delete: %v", err)
	}
	if deleted == nil || !deleted.IsDeleted {
		t.Fatalf("deleted = %v", deleted)
	}

	found, err := repo.GetByID(ctx, created.ID)
	if err != nil {
		t.Fatalf("get after delete: %v", err)
	}
	if found != nil {
		t.Fatal("a soft-deleted client must not be readable")
	}
}

type fakeDataSource struct {
	mu          sync.Mutex
	items       map[string]models.ClientInDb
	order       []string
	lastUpdate  map[string]any
	updateCalls int
}

func newFakeDataSource() *fakeDataSource {
	return &fakeDataSource{items: make(map[string]models.ClientInDb)}
}

func (f *fakeDataSource) Create(
	_ context.Context,
	client models.ClientInDb,
) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.items[client.ID] = client
	f.order = append(f.order, client.ID)
	return nil
}

func (f *fakeDataSource) All(
	_ context.Context,
) ([]models.ClientInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	result := make([]models.ClientInDb, 0, len(f.order))
	for _, id := range f.order {
		item := f.items[id]
		if !item.IsDeleted {
			result = append(result, item)
		}
	}
	return result, nil
}

func (f *fakeDataSource) ByID(
	_ context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	item, ok := f.items[clientID]
	if !ok || item.IsDeleted {
		return nil, nil
	}
	return &item, nil
}

func (f *fakeDataSource) ByPhone(
	_ context.Context,
	phone string,
) (*models.ClientInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, id := range f.order {
		item := f.items[id]
		if !item.IsDeleted && item.Phone == phone {
			return &item, nil
		}
	}
	return nil, nil
}

func (f *fakeDataSource) Search(
	_ context.Context,
	_ string,
) ([]models.ClientInDb, error) {
	return nil, nil
}

func (f *fakeDataSource) Update(
	_ context.Context,
	clientID string,
	fields map[string]any,
) (*models.ClientInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	item, ok := f.items[clientID]
	if !ok || item.IsDeleted {
		return nil, nil
	}

	for key, value := range fields {
		switch key {
		case "fullName":
			item.FullName = value.(string)
		case "phone":
			item.Phone = value.(string)
		case "email":
			item.Email = value.(*string)
		case "notes":
			item.Notes = value.(*string)
		case "searchPrefixes":
			item.SearchPrefixes = value.([]string)
		case "updatedAt":
			item.UpdatedAt = opt.Ptr(value.(int64))
		}
	}

	f.items[clientID] = item
	f.lastUpdate = make(map[string]any, len(fields))
	for key, value := range fields {
		f.lastUpdate[key] = value
	}
	f.updateCalls++
	return &item, nil
}

func (f *fakeDataSource) SoftDelete(
	_ context.Context,
	clientID string,
) (*models.ClientInDb, error) {
	f.mu.Lock()
	defer f.mu.Unlock()

	item, ok := f.items[clientID]
	if !ok || item.IsDeleted {
		return nil, nil
	}
	item.IsDeleted = true
	item.UpdatedAt = opt.Ptr(int64(999))
	f.items[clientID] = item
	return &item, nil
}
