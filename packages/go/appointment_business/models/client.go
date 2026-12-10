package models

import (
	"strings"

	"appointment_business/core/apperrors"
)

// BaseClient holds every business field of a client.
type BaseClient struct {
	FullName string  `bson:"fullName"`
	Phone    string  `bson:"phone"`
	Email    *string `bson:"email"`
	Notes    *string `bson:"notes"`
}

// CreateClient is what the repository receives to create a document.
type CreateClient = BaseClient

// ClientInDb is the stored document.
type ClientInDb struct {
	BaseClient     `bson:",inline"`
	ID             string   `bson:"id"`
	SearchPrefixes []string `bson:"searchPrefixes"`
	CreatedAt      int64    `bson:"createdAt"`
	UpdatedAt      *int64   `bson:"updatedAt"`
	IsDeleted      bool     `bson:"isDeleted"`
}

// Validate checks the required fields. See BaseAppointment.Validate for the
// rationale about the missing parse layer.
func (c BaseClient) Validate() error {
	if strings.TrimSpace(c.FullName) == "" {
		return apperrors.New("VALIDATION_ERROR", "fullName es obligatorio")
	}
	if strings.TrimSpace(c.Phone) == "" {
		return apperrors.New("VALIDATION_ERROR", "phone es obligatorio")
	}
	return nil
}
