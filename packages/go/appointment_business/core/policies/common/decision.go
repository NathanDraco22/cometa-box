// Package common holds the shared result type for pure business decisions.
package common

// Decision is the result of a pure validation.
//
// Allowed reports whether the action is permitted. When it is denied, Code
// carries a stable machine-readable reason and Reason describes it for humans.
type Decision struct {
	Allowed bool
	Code    string
	Reason  string
}

// Allow builds a positive decision.
func Allow() Decision {
	return Decision{Allowed: true}
}

// Deny builds a negative decision.
func Deny(code, reason string) Decision {
	return Decision{Allowed: false, Code: code, Reason: reason}
}
