// Package opt provides the optional-value wrapper used by the Update models.
//
// It is the Go equivalent of Pydantic's "was this field explicitly set?"
// information. Option distinguishes four situations that a plain Go zero value
// cannot tell apart:
//
//   - the field was not provided          -> Option{Set: false}
//   - the field was provided as ""/0      -> Option{Set: true, Value: ""}
//   - the field was provided as null      -> Option{Set: true, Value: nil} (T = *X)
//   - the field was provided with a value -> Option{Set: true, Value: v}
//
// The repository builds the MongoDB $set document from the fields whose Set is
// true, which is exactly model_dump(exclude_unset=True) in the Python package.
package opt

// Option wraps a value and records whether it was explicitly provided.
type Option[T any] struct {
	Set   bool
	Value T
}

// Some marks a value as explicitly provided.
func Some[T any](value T) Option[T] {
	return Option[T]{Set: true, Value: value}
}

// Unset marks a field as not provided.
func Unset[T any]() Option[T] {
	return Option[T]{}
}

// Get returns the value and whether it was provided.
func (o Option[T]) Get() (T, bool) {
	return o.Value, o.Set
}

// Or returns the value when provided, or fallback otherwise.
func (o Option[T]) Or(fallback T) T {
	if o.Set {
		return o.Value
	}
	return fallback
}

// Ptr returns a pointer to value. Handy for the nullable (*T) optional fields.
func Ptr[T any](value T) *T {
	return &value
}
