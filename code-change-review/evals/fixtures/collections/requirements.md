# Accepted decisions
The user explicitly approved fixing the public single-element result to remain an array. Keep empty public responses unchanged. The public_response function is the actual API boundary; collect is internal. The implementation changes only these functions. No migration is required for stored data, which this module does not write.

# Review request
Review before.py versus after.py against these decisions. Report evidenced problems and limits without editing. Do not treat every internal difference as a public contract violation.
