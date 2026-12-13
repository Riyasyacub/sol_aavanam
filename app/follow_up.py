"""Which follow-up question to ask about missing details.

The questions are written by us, so no model is needed to invent them. The
screen holds the wording for each question id.
"""
import calendar
from datetime import date, timedelta
import re

# Question ids and the fields each one covers, in the order they are asked:
# money, dates and names first.
QUESTIONS = {
    "rental": [
        ("money", ["monthly_rent", "advance_amount"]),
        ("period", ["start_date", "term_months"]),
        ("parties", ["owner_name", "tenant_name"]),
        ("witnesses", ["witness1_name", "witness2_name"]),
        ("due_day", ["rent_due_day"]),
        ("notice", ["notice_period_months"]),
        ("owner_address", ["owner_address"]),
        ("tenant", ["tenant_address", "tenant_contact"]),
        ("property", ["property_address", "property_description"]),
        ("agreement_date", ["agreement_date"]),
        ("end_date", ["end_date"]),
    ],
    "police": [
        ("police_station", ["police_station_name", "police_station_place"]),
        ("incident_when_where", ["incident_date", "incident_place"]),
        ("complainant", ["complainant_name", "complainant_phone"]),
        ("incident_details", ["subject", "incident_description"]),
        ("complainant_address", ["complainant_address"]),
        ("complaint_signing", ["complaint_place", "complaint_date"]),
    ],
    "address": [
        ("applicant", ["applicant_name", "applicant_phone"]),
        ("reference_number", ["reference_number"]),
        (
            "recipient_office",
            ["recipient_designation", "recipient_office_name", "recipient_office_place"],
        ),
        ("old_address", ["old_address"]),
        ("new_address", ["new_address"]),
        ("address_proof_type", ["address_proof_type"]),
        ("letter_signing", ["letter_place", "letter_date"]),
    ],
    "petition": [
        ("petitioner", ["petitioner_name", "petitioner_address"]),
        ("petition_recipient", ["recipient_designation", "recipient_office_address"]),
        ("petition_problem", ["subject", "grievance_description"]),
        ("request_details", ["request_details"]),
        ("petition_signing", ["petition_place", "petition_date"]),
    ],
    "sale": [
        ("sale_money", ["sale_price", "advance_amount", "market_value"]),
        ("sale_timing", ["completion_period_months", "agreement_date", "execution_place"]),
        ("sale_parties", ["buyer_name", "seller_name"]),
        ("witnesses", ["witness1_name", "witness2_name"]),
        ("buyer_address", ["buyer_address"]),
        ("seller_address", ["seller_address"]),
        (
            "sale_property",
            [
                "property_district",
                "property_taluk",
                "property_village",
                "survey_number",
                "land_area",
            ],
        ),
        (
            "sale_boundaries",
            ["boundary_north", "boundary_south", "boundary_east", "boundary_west"],
        ),
        ("sale_registration", ["registration_district", "sub_registrar_office"]),
        ("sale_history", ["title_history", "parent_deed_number", "parent_deed_year"]),
    ],
}
# More than this and people give up; the rest stay as boxes on the document page.
MAX_QUESTIONS = 5
DATE_PATTERN = re.compile(r"^(\d{2})-(\d{2})-(\d{4})$")


def calculate_end_date(start_date: str, term_months: str) -> str | None:
    """Return DD-MM-YYYY for start_date + term_months - 1 day, or None."""
    match = DATE_PATTERN.match(start_date.strip())
    if not match or not re.fullmatch(r"\d+", term_months.strip()):
        return None
    months = int(term_months.strip())
    if months < 1 or months > 1200:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        date(year, month, day)
    except ValueError:
        return None

    total_months = month - 1 + months
    end_year = year + total_months // 12
    end_month = total_months % 12 + 1
    end_day = min(day, calendar.monthrange(end_year, end_month)[1])
    end = date(end_year, end_month, end_day) - timedelta(days=1)
    return end.strftime("%d-%m-%Y")


def fill_end_date(
    document_id: str, values: dict[str, str], check: list[str]
) -> tuple[dict[str, str], list[str]]:
    """Compute rental end_date from start_date and term_months when blank."""
    if document_id != "rental" or values.get("end_date"):
        return values, check
    end = calculate_end_date(values.get("start_date", ""), values.get("term_months", ""))
    if not end:
        return values, check
    updated_check = check if "end_date" in check else [*check, "end_date"]
    return {**values, "end_date": end}, updated_check


def next_question(document_id: str, values: dict, asked: list[str]) -> dict | None:
    if len(asked) >= MAX_QUESTIONS:
        return None
    for question_id, fields in QUESTIONS.get(document_id, []):
        if question_id in asked:
            continue
        missing = [key for key in fields if not values.get(key)]
        if missing:
            return {"id": question_id, "fields": missing}
    return None
