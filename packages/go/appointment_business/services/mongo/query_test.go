package mongo

import (
	"testing"

	"go.mongodb.org/mongo-driver/v2/bson"
)

func TestRangeQueryIncludesRecurringSeriesClause(t *testing.T) {
	query := rangeQuery(RangeFilter{StartMs: 100, EndMs: 200})

	deleted, ok := query["isDeleted"].(bson.M)
	if !ok || deleted["$ne"] != true {
		t.Fatalf("isDeleted = %#v, want {$ne: true}", query["isDeleted"])
	}

	clauses, ok := query["$or"].(bson.A)
	if !ok || len(clauses) != 2 {
		t.Fatalf("$or = %#v, want two clauses", query["$or"])
	}

	direct, ok := clauses[0].(bson.M)
	if !ok {
		t.Fatalf("direct clause = %#v", clauses[0])
	}
	if direct["startAt"].(bson.M)["$lt"] != int64(200) {
		t.Errorf("direct startAt = %#v", direct["startAt"])
	}
	if direct["endAt"].(bson.M)["$gt"] != int64(100) {
		t.Errorf("direct endAt = %#v", direct["endAt"])
	}

	recurring, ok := clauses[1].(bson.M)
	if !ok {
		t.Fatalf("recurring clause = %#v", clauses[1])
	}
	if recurring["rrule"].(bson.M)["$type"] != "string" {
		t.Errorf("recurring rrule = %#v", recurring["rrule"])
	}
	if recurring["startAt"].(bson.M)["$lte"] != int64(200) {
		t.Errorf("recurring startAt = %#v", recurring["startAt"])
	}
}

func TestRangeQueryAppliesOptionalFilters(t *testing.T) {
	assigned := "user-1"
	status := "scheduled"

	query := rangeQuery(RangeFilter{
		StartMs:        0,
		EndMs:          1000,
		AssignedUserID: &assigned,
		Status:         &status,
	})

	if query["assignedUserId"] != assigned {
		t.Errorf("assignedUserId = %#v", query["assignedUserId"])
	}
	if query["status"] != status {
		t.Errorf("status = %#v", query["status"])
	}
}

func TestRangeQueryOmitsAbsentFilters(t *testing.T) {
	query := rangeQuery(RangeFilter{StartMs: 0, EndMs: 1000})

	if _, ok := query["assignedUserId"]; ok {
		t.Error("assignedUserId must be omitted when nil")
	}
	if _, ok := query["status"]; ok {
		t.Error("status must be omitted when nil")
	}
}
