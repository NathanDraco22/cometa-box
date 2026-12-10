// Package appointments holds the appointment repository: the business rules
// that coordinate the data source and the pure policies.
package appointments

import (
	"context"
	"sort"
	"strconv"

	"appointment_business/core/apperrors"
	appointmentpolicy "appointment_business/core/policies/appointments"
	"appointment_business/models"
	"appointment_business/opt"
	"appointment_business/tools"
)

// RecurrenceWindowMs bounds the recurrence expansion used by the overlap check:
// 90 days on each side is enough for daily/weekly series and keeps the query
// predictable.
const RecurrenceWindowMs int64 = 90 * 24 * 60 * 60 * 1000

// DataSource is the port the repository depends on. The MongoDB implementation
// lives in data/; tests provide an in-memory fake.
type DataSource interface {
	Create(ctx context.Context, appointment models.AppointmentInDb) error
	All(ctx context.Context) ([]models.AppointmentInDb, error)
	ByID(ctx context.Context, appointmentID string) (*models.AppointmentInDb, error)
	ForOverlap(
		ctx context.Context,
		startMs int64,
		endMs int64,
		assignedUserID string,
	) ([]models.AppointmentInDb, error)
	InRange(
		ctx context.Context,
		startMs int64,
		endMs int64,
		assignedUserID *string,
		status *string,
		search *string,
	) ([]models.AppointmentInDb, error)
	Search(ctx context.Context, query string) ([]models.AppointmentInDb, error)
	Update(
		ctx context.Context,
		appointmentID string,
		fields map[string]any,
	) (*models.AppointmentInDb, error)
	SoftDelete(
		ctx context.Context,
		appointmentID string,
	) (*models.AppointmentInDb, error)
}

// Repository coordinates the appointment rules.
type Repository struct {
	ds DataSource
}

// New builds a repository over a data source.
func New(ds DataSource) *Repository {
	return &Repository{ds: ds}
}

// SlotQuery describes the calendar slot to validate.
type SlotQuery struct {
	StartAt              int64
	EndAt                int64
	AssignedUserID       string
	RRule                *string
	ExcludeAppointmentID string
	ExcludeSeriesID      string
}

// RangeParams describes a calendar range query.
type RangeParams struct {
	StartMs          int64
	EndMs            int64
	AssignedUserID   *string
	Status           *string
	ExpandRecurrence bool
	Search           *string
	Limit            *int
	Offset           int
}

// Create validates the slot and inserts a new appointment.
func (r *Repository) Create(
	ctx context.Context,
	input models.CreateAppointment,
) (models.AppointmentInDb, error) {
	input.ApplyDefaults()
	if err := input.Validate(); err != nil {
		return models.AppointmentInDb{}, err
	}

	if err := r.AssertSlotAvailable(ctx, SlotQuery{
		StartAt:        input.StartAt,
		EndAt:          input.EndAt,
		AssignedUserID: input.AssignedUserID,
		RRule:          input.RRule,
	}); err != nil {
		return models.AppointmentInDb{}, err
	}

	if input.RecurrenceExceptionDates == nil {
		input.RecurrenceExceptionDates = []int64{}
	}

	document := models.AppointmentInDb{
		BaseAppointment: input,
		ID:              tools.NewUUID(),
		SearchPrefixes:  buildSearchPrefixes(input),
		CreatedAt:       tools.NowMs(),
	}
	if err := r.ds.Create(ctx, document); err != nil {
		return models.AppointmentInDb{}, err
	}
	return document, nil
}

// All returns every non-deleted appointment.
func (r *Repository) All(ctx context.Context) ([]models.AppointmentInDb, error) {
	return r.ds.All(ctx)
}

// GetByID returns one appointment or nil.
func (r *Repository) GetByID(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	return r.ds.ByID(ctx, appointmentID)
}

// Search runs the text index.
func (r *Repository) Search(
	ctx context.Context,
	query string,
) ([]models.AppointmentInDb, error) {
	return r.ds.Search(ctx, query)
}

// InRange returns the appointments of a window, optionally expanding recurring
// series into concrete occurrences.
func (r *Repository) InRange(
	ctx context.Context,
	params RangeParams,
) ([]models.AppointmentInDb, error) {
	documents, err := r.ds.InRange(
		ctx,
		params.StartMs,
		params.EndMs,
		params.AssignedUserID,
		params.Status,
		params.Search,
	)
	if err != nil {
		return nil, err
	}

	projected := make([]models.AppointmentInDb, 0, len(documents))
	for _, document := range documents {
		if document.IsDeleted {
			continue
		}

		if params.ExpandRecurrence &&
			document.RRule != nil &&
			!document.IsRecurrenceException {
			duration := document.EndAt - document.StartAt
			if duration < 0 {
				duration = 0
			}
			occurrences := tools.Expand(
				*document.RRule,
				document.StartAt,
				params.StartMs,
				params.EndMs,
				document.RecurrenceExceptionDates,
			)
			for _, occurrence := range occurrences {
				occurrenceDocument := document.Clone()
				occurrenceDocument.StartAt = occurrence
				occurrenceDocument.EndAt = occurrence + duration
				occurrenceDocument.OriginalStartAt = opt.Ptr(document.StartAt)
				if occurrenceDocument.RecurrenceSeriesID == nil ||
					*occurrenceDocument.RecurrenceSeriesID == "" {
					occurrenceDocument.RecurrenceSeriesID = opt.Ptr(document.ID)
				}
				projected = append(projected, occurrenceDocument)
			}
			continue
		}

		if document.EndAt > params.StartMs && document.StartAt < params.EndMs {
			projected = append(projected, document)
		}
	}

	sort.SliceStable(projected, func(i, j int) bool {
		return projected[i].StartAt < projected[j].StartAt
	})

	if params.Offset > 0 {
		if params.Offset >= len(projected) {
			projected = nil
		} else {
			projected = projected[params.Offset:]
		}
	}
	if params.Limit != nil && *params.Limit >= 0 && *params.Limit < len(projected) {
		projected = projected[:*params.Limit]
	}

	return projected, nil
}

// Update applies a partial update and revalidates the slot when needed.
func (r *Repository) Update(
	ctx context.Context,
	appointmentID string,
	update models.UpdateAppointment,
) (*models.AppointmentInDb, error) {
	fields := update.Fields()
	if len(fields) == 0 {
		return r.GetByID(ctx, appointmentID)
	}

	existing, err := r.GetByID(ctx, appointmentID)
	if err != nil {
		return nil, err
	}
	if existing == nil {
		return nil, nil
	}

	merged := existing.Clone()
	update.ApplyTo(&merged.BaseAppointment)

	if err := r.validateTimeAndRule(merged.StartAt, merged.EndAt, merged.RRule); err != nil {
		return nil, err
	}

	if update.SlotChanged() {
		excludeSeriesID := ""
		if merged.RecurrenceSeriesID != nil && *merged.RecurrenceSeriesID != "" {
			excludeSeriesID = *merged.RecurrenceSeriesID
		} else if merged.RRule != nil {
			excludeSeriesID = merged.ID
		}

		if err := r.AssertSlotAvailable(ctx, SlotQuery{
			StartAt:              merged.StartAt,
			EndAt:                merged.EndAt,
			AssignedUserID:       merged.AssignedUserID,
			RRule:                merged.RRule,
			ExcludeAppointmentID: appointmentID,
			ExcludeSeriesID:      excludeSeriesID,
		}); err != nil {
			return nil, err
		}
	}

	if nextStatus, ok := update.Status.Get(); ok && nextStatus != existing.Status {
		decision := policyFromDocument(*existing).
			CanTransitionStatus(string(nextStatus))
		if !decision.Allowed {
			return nil, apperrors.New(decision.Code, decision.Reason)
		}
		if nextStatus == models.StatusConfirmed {
			fields["confirmedAt"] = tools.NowMs()
		}
	}

	fields["searchPrefixes"] = buildSearchPrefixes(merged.BaseAppointment)
	fields["updatedAt"] = tools.NowMs()

	return r.ds.Update(ctx, appointmentID, fields)
}

// ChangeStatus is the shortcut used by explicit status endpoints.
func (r *Repository) ChangeStatus(
	ctx context.Context,
	appointmentID string,
	status models.AppointmentStatus,
	cancelledReason *string,
) (*models.AppointmentInDb, error) {
	update := models.UpdateAppointment{Status: opt.Some(status)}
	if cancelledReason != nil {
		update.CancelledReason = opt.Some(cancelledReason)
	}
	return r.Update(ctx, appointmentID, update)
}

// Delete performs a soft delete.
func (r *Repository) Delete(
	ctx context.Context,
	appointmentID string,
) (*models.AppointmentInDb, error) {
	return r.ds.SoftDelete(ctx, appointmentID)
}

// AssertSlotAvailable validates the range, the RRULE and the assignee calendar.
func (r *Repository) AssertSlotAvailable(
	ctx context.Context,
	query SlotQuery,
) error {
	if err := r.validateTimeAndRule(query.StartAt, query.EndAt, query.RRule); err != nil {
		return err
	}

	windowStart := query.StartAt - RecurrenceWindowMs
	windowEnd := query.EndAt + RecurrenceWindowMs

	candidates, err := r.ds.ForOverlap(
		ctx,
		windowStart,
		windowEnd,
		query.AssignedUserID,
	)
	if err != nil {
		return err
	}

	ranges := make([][2]int64, 0, len(candidates))
	for _, candidate := range candidates {
		if candidate.AssignedUserID != query.AssignedUserID {
			continue
		}
		if query.ExcludeAppointmentID != "" &&
			candidate.ID == query.ExcludeAppointmentID {
			continue
		}
		if query.ExcludeSeriesID != "" &&
			candidate.RecurrenceSeriesID != nil &&
			*candidate.RecurrenceSeriesID == query.ExcludeSeriesID {
			continue
		}

		policy := policyFromDocument(candidate)
		if !policy.IsActiveForOverlap() {
			continue
		}

		ranges = append(ranges, expandOverlapRanges(candidate, windowStart, windowEnd)...)
	}

	checker := appointmentpolicy.AppointmentPolicy{
		Status:  string(models.StatusScheduled),
		StartAt: query.StartAt,
		EndAt:   query.EndAt,
	}
	if checker.HasOverlap(query.StartAt, query.EndAt, ranges) {
		return apperrors.New(
			"APPOINTMENT_OVERLAP",
			"El usuario asignado ya tiene una cita que se solapa con "+
				"el rango ["+formatRange(query.StartAt, query.EndAt)+").",
		)
	}
	return nil
}

func (r *Repository) validateTimeAndRule(
	startAt int64,
	endAt int64,
	rule *string,
) error {
	policy := appointmentpolicy.AppointmentPolicy{
		Status:  string(models.StatusScheduled),
		StartAt: startAt,
		EndAt:   endAt,
		RRule:   rule,
	}

	rangeDecision := policy.ValidateTimeRange(startAt, endAt)
	if !rangeDecision.Allowed {
		return apperrors.New(rangeDecision.Code, rangeDecision.Reason)
	}

	ruleDecision := policy.ValidateRRule(rule)
	if !ruleDecision.Allowed {
		return apperrors.New(ruleDecision.Code, ruleDecision.Reason)
	}
	return nil
}

func policyFromDocument(document models.AppointmentInDb) appointmentpolicy.AppointmentPolicy {
	return appointmentpolicy.AppointmentPolicy{
		Status:                string(document.Status),
		StartAt:               document.StartAt,
		EndAt:                 document.EndAt,
		RRule:                 document.RRule,
		IsDeleted:             document.IsDeleted,
		IsRecurrenceException: document.IsRecurrenceException,
	}
}

func expandOverlapRanges(
	document models.AppointmentInDb,
	windowStart int64,
	windowEnd int64,
) [][2]int64 {
	policy := policyFromDocument(document)
	duration := document.EndAt - document.StartAt
	if duration < 0 {
		duration = 0
	}

	if policy.IsRecurring() && !policy.IsExceptionOccurrence() {
		occurrences := tools.Expand(
			*document.RRule,
			document.StartAt,
			windowStart,
			windowEnd,
			document.RecurrenceExceptionDates,
		)
		ranges := make([][2]int64, 0, len(occurrences))
		for _, occurrence := range occurrences {
			ranges = append(ranges, [2]int64{occurrence, occurrence + duration})
		}
		return ranges
	}

	return [][2]int64{{document.StartAt, document.EndAt}}
}

func buildSearchPrefixes(appointment models.BaseAppointment) []string {
	return tools.GeneratePrefixes(
		tools.Deref(appointment.Title),
		appointment.Reason,
		tools.Deref(appointment.ServiceType),
		appointment.ClientName,
		appointment.ClientPhone,
	)
}

func formatRange(startAt int64, endAt int64) string {
	return strconv.FormatInt(startAt, 10) + ", " + strconv.FormatInt(endAt, 10)
}
