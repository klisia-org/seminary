# 123 — Credits are fractional

**Date:** 2026-11-28
**Status:** Accepted 2026-11-28; implemented 2026-11-28 (with tamias 5a78c68, oikonomos 4ddd7d6, aretenic 64a9da8)
**Related:** 114 (course catalog), 115 (catalog years), 119 (final grades and transcripts)

## Context

Every credit field is an Int: course, program course, catalog course, both enrollment rows,
enrollment totals, track and program requirements. Schools award 0.5- and 1.5-credit courses,
and quarter-to-semester conversions give values like 2.67. The partner transfer fields are already
Float, and the import then truncates them with `int()`, so a 0.5-credit transfer becomes 0. No live
school has data yet, so an Int column becomes Float without losing values.

## Decision

1. **Credit fields are Float with precision 2.** This covers every field that holds a credit count
   or a credit threshold. Hours, days and minutes stay Int.
2. **Code reads credits with `flt()`.** The `int()`, `cint()` and `parseInt` casts on credit values
   go. Sums are rounded to 2 places when they are stored.
3. **Credits display without trailing zeros.** A `format_credits` helper (Python and JS) shows 3
   as `3` and 1.5 as `1.5`, on the portal, transcripts, the catalog and print formats.
4. **Apps that extend seminary follow the same rule.** Their credit thresholds become Float in the
   same change.

## Consequences

- Fractional courses, transfers and conversions are recorded as awarded, and the totals add up.
- Comparisons with a requirement use rounded values, so 2.67 + 0.33 meets 3.
- Exports and integrations that expected integers now get decimals.

**Rejected:**
- Storing tenths or hundredths of a credit as an Int. It is exact, but every form, report and
  import would have to scale the value.
