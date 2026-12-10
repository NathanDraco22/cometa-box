// Package apperrors defines the stable business error contract: every domain
// failure carries a machine-readable Code and a human-readable Reason.
//
// The HTTP layer is expected to serialize a BusinessRuleError as
// {"detail": "CODE: reason", "code": "CODE", "reason": "reason"}, matching the
// FastAPI backend. Clients must branch on Code, never on Reason.
//
// The package is named apperrors (not errors) so callers can keep using the
// standard library errors package without aliasing it everywhere.
package apperrors

import "errors"

// BusinessRuleError is a domain failure. It is intentionally a pointer type so
// errors.As can recover it without copying.
type BusinessRuleError struct {
	Code   string
	Reason string
}

// Error implements the error interface.
func (e *BusinessRuleError) Error() string {
	if e.Reason == "" {
		return e.Code
	}
	return e.Code + ": " + e.Reason
}

// New builds a business error.
func New(code, reason string) error {
	return &BusinessRuleError{Code: code, Reason: reason}
}

// Code returns the business code carried by err, or "" when it is not a
// BusinessRuleError.
func Code(err error) string {
	var businessErr *BusinessRuleError
	if errors.As(err, &businessErr) {
		return businessErr.Code
	}
	return ""
}

// IsCode reports whether err is a BusinessRuleError with the given code.
func IsCode(err error, code string) bool {
	return Code(err) == code
}

// IsBusinessError reports whether err belongs to the domain error contract.
func IsBusinessError(err error) bool {
	var businessErr *BusinessRuleError
	return errors.As(err, &businessErr)
}
