# Copyright (c) 2026, SeminaryERP and contributors
# For license information, please see license.txt

"""Credit values are fractional (decisions/123).

Read every credit count or credit threshold with ``credits()``, which rounds to
2 places, so sums such as 2.67 + 0.33 compare equal to 3. Show them with
``format_credits()``, which drops trailing zeros (3, 1.5, 2.67).
"""

from frappe.utils import flt, fmt_money

PRECISION = 2


def credits(value) -> float:
	"""A credit value rounded to 2 places; None and "" are 0."""
	return flt(value, PRECISION)


def format_credits(value) -> str:
	"""3 -> "3", 1.5 -> "1.5", 2.666 -> "2.67", in the site's number format."""
	value = credits(value)
	for digits in range(PRECISION + 1):
		if flt(value, digits) == value:
			break
	return fmt_money(value, precision=digits)
