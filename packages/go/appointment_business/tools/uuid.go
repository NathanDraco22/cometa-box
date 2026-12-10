package tools

import "github.com/google/uuid"

// NewUUID returns a new UUID v4 as string.
func NewUUID() string {
	return uuid.NewString()
}
