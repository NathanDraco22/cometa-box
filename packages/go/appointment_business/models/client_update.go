package models

import "appointment_business/opt"

// UpdateClient is a partial update. See UpdateAppointment for the Option
// semantics.
type UpdateClient struct {
	FullName opt.Option[string]
	Phone    opt.Option[string]
	Email    opt.Option[*string]
	Notes    opt.Option[*string]
}

// Fields returns the MongoDB $set document with only the provided fields.
func (u UpdateClient) Fields() map[string]any {
	fields := make(map[string]any)

	if value, ok := u.FullName.Get(); ok {
		fields["fullName"] = value
	}
	if value, ok := u.Phone.Get(); ok {
		fields["phone"] = value
	}
	if value, ok := u.Email.Get(); ok {
		fields["email"] = value
	}
	if value, ok := u.Notes.Get(); ok {
		fields["notes"] = value
	}

	return fields
}

// ApplyTo overlays the provided fields on a client.
func (u UpdateClient) ApplyTo(client *BaseClient) {
	if value, ok := u.FullName.Get(); ok {
		client.FullName = value
	}
	if value, ok := u.Phone.Get(); ok {
		client.Phone = value
	}
	if value, ok := u.Email.Get(); ok {
		client.Email = value
	}
	if value, ok := u.Notes.Get(); ok {
		client.Notes = value
	}
}
