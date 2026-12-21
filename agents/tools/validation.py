from datetime import date
import re


IATA_CODE_RE = re.compile(r'^[A-Za-z]{3}$')


def validate_date_range(start_value, end_value, start_label, end_label, today=None):
    today = today or date.today()
    if not isinstance(start_value, str):
        return f'{start_label} must be provided in YYYY-MM-DD format.'

    parsed_dates = []
    date_values = [(start_value, start_label)]
    if end_value is not None:
        date_values.append((end_value, end_label))

    for value, label in date_values:
        if not isinstance(value, str):
            return f'{label} must be provided in YYYY-MM-DD format.'
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            return f'{label} must be a valid date in YYYY-MM-DD format.'
        if parsed.isoformat() != value:
            return f'{label} must use YYYY-MM-DD format.'
        if parsed < today:
            return f'{label} cannot be in the past.'
        parsed_dates.append(parsed)

    if len(parsed_dates) == 2 and parsed_dates[1] <= parsed_dates[0]:
        return f'{end_label} must be after {start_label}.'
    return None


def validate_iata_code(value, label):
    if not isinstance(value, str) or not IATA_CODE_RE.fullmatch(value):
        return f'{label} must be a three-letter IATA airport code.'
    return None
