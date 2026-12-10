package tools

import (
	"sort"
	"strings"
)

// GeneratePrefixes builds the searchPrefixes list from one or more text fields.
//
// Every word is lowercased and all of its prefixes are collected so the MongoDB
// text index can match partial words. The result is sorted and deduplicated,
// exactly like the Python implementation.
func GeneratePrefixes(texts ...string) []string {
	prefixes := make(map[string]struct{})

	for _, text := range texts {
		for _, word := range strings.Fields(strings.ToLower(text)) {
			// Index by rune, not by byte: Python slices characters, and a
			// byte slice would produce invalid UTF-8 for accented words.
			runes := []rune(word)
			for index := 1; index <= len(runes); index++ {
				prefixes[string(runes[:index])] = struct{}{}
			}
		}
	}

	result := make([]string, 0, len(prefixes))
	for prefix := range prefixes {
		result = append(result, prefix)
	}
	sort.Strings(result)
	return result
}

// Deref returns the pointed string or "" when the pointer is nil.
func Deref(value *string) string {
	if value == nil {
		return ""
	}
	return *value
}
