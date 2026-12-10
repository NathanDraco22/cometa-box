package models

import "appointment_business/opt"

// UpdateAppointment is a partial update. An unset Option means "leave the
// stored value untouched"; a set Option is written to the document.
//
// Nullable fields are Option[*T] so the caller can distinguish:
//
//	opt.Unset[*string]()        -> do not touch the field
//	opt.Some((*string)(nil))    -> write null (clear the field)
//	opt.Some(opt.Ptr("notes"))  -> write a value
//
// Non-nullable fields are Option[T]: Go does not allow writing null into them,
// which also fixes a latent bug in the Python model where UpdateAppointment
// accepts None for required columns.
type UpdateAppointment struct {
	Title                    opt.Option[*string]
	Reason                   opt.Option[string]
	ServiceType              opt.Option[*string]
	Modality                 opt.Option[Modality]
	Location                 opt.Option[*string]
	Priority                 opt.Option[Priority]
	ClientID                 opt.Option[string]
	ClientName               opt.Option[string]
	ClientPhone              opt.Option[string]
	AssignedUserID           opt.Option[string]
	AssignedUserName         opt.Option[string]
	CreatedByUserID          opt.Option[string]
	StartAt                  opt.Option[int64]
	EndAt                    opt.Option[int64]
	Status                   opt.Option[AppointmentStatus]
	ConfirmedAt              opt.Option[*int64]
	CancelledReason          opt.Option[*string]
	Notes                    opt.Option[*string]
	InternalNotes            opt.Option[*string]
	SourceRequestID          opt.Option[*string]
	RRule                    opt.Option[*string]
	RecurrenceSeriesID       opt.Option[*string]
	RecurrenceExceptionDates opt.Option[[]int64]
	IsRecurrenceException    opt.Option[bool]
	OriginalStartAt          opt.Option[*int64]
}

// Fields returns the MongoDB $set document with only the provided fields.
func (u UpdateAppointment) Fields() map[string]any {
	fields := make(map[string]any)

	if value, ok := u.Title.Get(); ok {
		fields["title"] = value
	}
	if value, ok := u.Reason.Get(); ok {
		fields["reason"] = value
	}
	if value, ok := u.ServiceType.Get(); ok {
		fields["serviceType"] = value
	}
	if value, ok := u.Modality.Get(); ok {
		fields["modality"] = value
	}
	if value, ok := u.Location.Get(); ok {
		fields["location"] = value
	}
	if value, ok := u.Priority.Get(); ok {
		fields["priority"] = value
	}
	if value, ok := u.ClientID.Get(); ok {
		fields["clientId"] = value
	}
	if value, ok := u.ClientName.Get(); ok {
		fields["clientName"] = value
	}
	if value, ok := u.ClientPhone.Get(); ok {
		fields["clientPhone"] = value
	}
	if value, ok := u.AssignedUserID.Get(); ok {
		fields["assignedUserId"] = value
	}
	if value, ok := u.AssignedUserName.Get(); ok {
		fields["assignedUserName"] = value
	}
	if value, ok := u.CreatedByUserID.Get(); ok {
		fields["createdByUserId"] = value
	}
	if value, ok := u.StartAt.Get(); ok {
		fields["startAt"] = value
	}
	if value, ok := u.EndAt.Get(); ok {
		fields["endAt"] = value
	}
	if value, ok := u.Status.Get(); ok {
		fields["status"] = value
	}
	if value, ok := u.ConfirmedAt.Get(); ok {
		fields["confirmedAt"] = value
	}
	if value, ok := u.CancelledReason.Get(); ok {
		fields["cancelledReason"] = value
	}
	if value, ok := u.Notes.Get(); ok {
		fields["notes"] = value
	}
	if value, ok := u.InternalNotes.Get(); ok {
		fields["internalNotes"] = value
	}
	if value, ok := u.SourceRequestID.Get(); ok {
		fields["sourceRequestId"] = value
	}
	if value, ok := u.RRule.Get(); ok {
		fields["rrule"] = value
	}
	if value, ok := u.RecurrenceSeriesID.Get(); ok {
		fields["recurrenceSeriesId"] = value
	}
	if value, ok := u.RecurrenceExceptionDates.Get(); ok {
		fields["recurrenceExceptionDates"] = value
	}
	if value, ok := u.IsRecurrenceException.Get(); ok {
		fields["isRecurrenceException"] = value
	}
	if value, ok := u.OriginalStartAt.Get(); ok {
		fields["originalStartAt"] = value
	}

	return fields
}

// ApplyTo overlays the provided fields on an appointment. Together with Fields
// it mirrors the Python "merged dict" used to validate the resulting state and
// rebuild searchPrefixes.
func (u UpdateAppointment) ApplyTo(appointment *BaseAppointment) {
	if value, ok := u.Title.Get(); ok {
		appointment.Title = value
	}
	if value, ok := u.Reason.Get(); ok {
		appointment.Reason = value
	}
	if value, ok := u.ServiceType.Get(); ok {
		appointment.ServiceType = value
	}
	if value, ok := u.Modality.Get(); ok {
		appointment.Modality = value
	}
	if value, ok := u.Location.Get(); ok {
		appointment.Location = value
	}
	if value, ok := u.Priority.Get(); ok {
		appointment.Priority = value
	}
	if value, ok := u.ClientID.Get(); ok {
		appointment.ClientID = value
	}
	if value, ok := u.ClientName.Get(); ok {
		appointment.ClientName = value
	}
	if value, ok := u.ClientPhone.Get(); ok {
		appointment.ClientPhone = value
	}
	if value, ok := u.AssignedUserID.Get(); ok {
		appointment.AssignedUserID = value
	}
	if value, ok := u.AssignedUserName.Get(); ok {
		appointment.AssignedUserName = value
	}
	if value, ok := u.CreatedByUserID.Get(); ok {
		appointment.CreatedByUserID = value
	}
	if value, ok := u.StartAt.Get(); ok {
		appointment.StartAt = value
	}
	if value, ok := u.EndAt.Get(); ok {
		appointment.EndAt = value
	}
	if value, ok := u.Status.Get(); ok {
		appointment.Status = value
	}
	if value, ok := u.ConfirmedAt.Get(); ok {
		appointment.ConfirmedAt = value
	}
	if value, ok := u.CancelledReason.Get(); ok {
		appointment.CancelledReason = value
	}
	if value, ok := u.Notes.Get(); ok {
		appointment.Notes = value
	}
	if value, ok := u.InternalNotes.Get(); ok {
		appointment.InternalNotes = value
	}
	if value, ok := u.SourceRequestID.Get(); ok {
		appointment.SourceRequestID = value
	}
	if value, ok := u.RRule.Get(); ok {
		appointment.RRule = value
	}
	if value, ok := u.RecurrenceSeriesID.Get(); ok {
		appointment.RecurrenceSeriesID = value
	}
	if value, ok := u.RecurrenceExceptionDates.Get(); ok {
		appointment.RecurrenceExceptionDates = value
	}
	if value, ok := u.IsRecurrenceException.Get(); ok {
		appointment.IsRecurrenceException = value
	}
	if value, ok := u.OriginalStartAt.Get(); ok {
		appointment.OriginalStartAt = value
	}
}

// SlotChanged reports whether the update can affect calendar availability.
func (u UpdateAppointment) SlotChanged() bool {
	return u.StartAt.Set ||
		u.EndAt.Set ||
		u.AssignedUserID.Set ||
		u.RRule.Set ||
		u.RecurrenceExceptionDates.Set
}
