package tools

import "time"

// NowMs returns the current UTC time as Unix milliseconds.
//
// The domain deliberately keeps timestamps as int64 milliseconds instead of
// time.Time: it is the wire/storage contract (createdAt, updatedAt, startAt,
// endAt) and it survives negative values for pre-1970 dates.
func NowMs() int64 {
	return time.Now().UTC().UnixMilli()
}
