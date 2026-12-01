"""decisions/124: referees answer the program's reference questions.

Seed the pastoral reference set and link it to programs that require
references. Applications made before 124 have no Reference Requests and
`reference_requests_sent` unset, so they are not held for references.
"""


def execute():
	from seminary.seminary import references

	references.setup()
