class_name GameClock

# ---------------------------------------------------------------------------
# GameClock — conversions from the one canonical time value, GM.absolute_day.
# absolute_day 0 is Yr1 Mo1 Wk1 Day1. Every other calendar field is derived.
# Year = 12 months x 4 weeks x 7 days = 336 days.
# ---------------------------------------------------------------------------

const DAYS_PER_WEEK   := 7
const WEEKS_PER_MONTH := 4
const MONTHS_PER_YEAR := 12
const DAYS_PER_MONTH  := DAYS_PER_WEEK * WEEKS_PER_MONTH
const DAYS_PER_YEAR   := DAYS_PER_MONTH * MONTHS_PER_YEAR


static func day_of_week(d: int) -> int:
	return d % DAYS_PER_WEEK + 1


@warning_ignore("integer_division")
static func week_of_month(d: int) -> int:
	return (d / DAYS_PER_WEEK) % WEEKS_PER_MONTH + 1


@warning_ignore("integer_division")
static func month(d: int) -> int:
	return (d / DAYS_PER_MONTH) % MONTHS_PER_YEAR + 1


@warning_ignore("integer_division")
static func year(d: int) -> int:
	return d / DAYS_PER_YEAR + 1


# Monotonic week counter, 1-based. Week 1 is days 0..6.
@warning_ignore("integer_division")
static func absolute_week(d: int) -> int:
	return d / DAYS_PER_WEEK + 1


static func day_for(y: int, m: int, w: int, dow: int) -> int:
	return (y - 1) * DAYS_PER_YEAR + (m - 1) * DAYS_PER_MONTH + (w - 1) * DAYS_PER_WEEK + (dow - 1)


static func label(d: int) -> String:
	return "Yr%d Mo%d Wk%d Day%d" % [year(d), month(d), week_of_month(d), day_of_week(d)]
