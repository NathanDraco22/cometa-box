package apperrors_test

import (
	"errors"
	"fmt"
	"testing"

	"appointment_business/core/apperrors"
)

func TestBusinessRuleErrorKeepsCodeAndReason(t *testing.T) {
	err := apperrors.New("APPOINTMENT_OVERLAP", "slot taken")

	if err.Error() != "APPOINTMENT_OVERLAP: slot taken" {
		t.Fatalf("Error() = %q", err.Error())
	}
	if !apperrors.IsBusinessError(err) {
		t.Fatal("error must be recognized as a business error")
	}
	if !apperrors.IsCode(err, "APPOINTMENT_OVERLAP") {
		t.Fatalf("Code() = %q", apperrors.Code(err))
	}
}

func TestCodeSurvivesWrapping(t *testing.T) {
	err := fmt.Errorf("create appointment: %w", apperrors.New("INVALID_RRULE", "bad rule"))

	if got := apperrors.Code(err); got != "INVALID_RRULE" {
		t.Fatalf("Code() = %q, want INVALID_RRULE", got)
	}
	if !errors.Is(err, err) {
		t.Fatal("sanity check failed")
	}
}

func TestCodeReturnsEmptyForForeignErrors(t *testing.T) {
	if got := apperrors.Code(errors.New("plain")); got != "" {
		t.Fatalf("Code() = %q, want empty", got)
	}
}
