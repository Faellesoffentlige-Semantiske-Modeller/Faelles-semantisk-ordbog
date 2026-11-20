"""Creating and listing organisations."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, Request, current_app, render_template, request

from ..models import OrganisationForm, OrganisationOption
from . import current_repository

bp = Blueprint("organisations", __name__)

# ids of the inputs that field errors attach to (and the error summary links to)
LABEL_FIELD = "label"
PREF_LABEL_DA_FIELD = "pref_label_da"
FOUNDING_DATE_FIELD = "founding_date"
DISSOLUTION_DATE_FIELD = "dissolution_date"
SUB_ORGANIZATION_OF_FIELD = "sub_organization_of"
HAS_SUB_ORGANIZATION_FIELD = "has_sub_organization"

MISSING_LABEL = "Angiv en betegnelse."
MISSING_PREF_LABEL_DA = "Angiv en foretrukken term på dansk."
NOT_A_DATE = "Angiv en gyldig dato."
DISSOLVED_BEFORE_FOUNDED = "Nedlæggelsesdatoen må ikke ligge før grundlæggelsesdatoen."
UNKNOWN_ORGANISATION = "Vælg en organisation fra listen."
SAME_ORGANISATION = (
    "Den samme organisation kan ikke både være over og under den nye organisation."
)
STORE_UNAVAILABLE = "Kunne ikke hente organisationerne fra triplestoren"

ALT_LABEL_LANGUAGES = ("da", "en")


@bp.route("/opret", methods=["GET", "POST"])
def opret():
    """The form for a new organisation.

    A valid POST stores the organisation and shows the form again, empty,
    with a toast naming the organisation that was created. There is no
    redirect, so reloading that page asks the browser to post the form again.
    """
    errors: dict[str, str] = {}
    organisation = OrganisationForm()
    created = None  # the organisation this request created, for the toast
    repository = current_repository()
    options, error = _list_options(repository)

    if request.method == "POST":
        organisation = _submitted_organisation(request)
        errors = _validate(organisation, options)

        if not errors and error is None:
            try:
                iri = repository.create_organisation(organisation)
            except Exception as exc:  # noqa: BLE001 - surface the error in the UI
                current_app.logger.exception("Creating organisation failed")
                error = str(exc)
            else:
                created = OrganisationOption(iri=iri, title=organisation.pref_label_da)
                organisation = OrganisationForm()  # empty form for the next one
                options, error = _list_options(repository)  # now includes it

    return render_template(
        "organisation_form.html",
        errors=errors,
        error=error,
        created=created,
        organisation=organisation,
        options=options,
        label_field=LABEL_FIELD,
        pref_label_da_field=PREF_LABEL_DA_FIELD,
        founding_date_field=FOUNDING_DATE_FIELD,
        dissolution_date_field=DISSOLUTION_DATE_FIELD,
        sub_organization_of_field=SUB_ORGANIZATION_OF_FIELD,
        has_sub_organization_field=HAS_SUB_ORGANIZATION_FIELD,
    )


@bp.route("/liste", methods=["GET", "POST"])
def list():
    return render_template("organisations.html")


def _list_options(repository) -> tuple[list[OrganisationOption], str | None]:
    """The organisations for the dropdowns, and an error message if Fuseki failed."""
    try:
        return repository.list_organisations(), None
    except Exception:  # noqa: BLE001 - surface the error in the UI
        current_app.logger.exception("Listing organisations failed")
        return [], STORE_UNAVAILABLE


def _submitted_organisation(req: Request) -> OrganisationForm:
    """The form fields as an object. The upload code never sees the request."""

    def text(name: str) -> str:
        return req.form.get(name, "").strip()

    alt_label_lang = text("alt_label_lang")
    return OrganisationForm(
        label=text("label"),
        pref_label_da=text("pref_label_da"),
        pref_label_en=text("pref_label_en"),
        alt_label=text("alt_label"),
        alt_label_lang=(
            alt_label_lang if alt_label_lang in ALT_LABEL_LANGUAGES else "da"
        ),
        description_da=text("description_da"),
        description_en=text("description_en"),
        founding_date=text("founding_date"),
        dissolution_date=text("dissolution_date"),
        sub_organization_of=text("sub_organization_of"),
        has_sub_organization=text("has_sub_organization"),
    )


def _validate(
    organisation: OrganisationForm, options: list[OrganisationOption]
) -> dict[str, str]:
    """Input id -> message for every problem, in form order."""
    errors: dict[str, str] = {}
    if not organisation.label:
        errors[LABEL_FIELD] = MISSING_LABEL
    if not organisation.pref_label_da:
        errors[PREF_LABEL_DA_FIELD] = MISSING_PREF_LABEL_DA

    founded = _parse_date(organisation.founding_date)
    dissolved = _parse_date(organisation.dissolution_date)
    if organisation.founding_date and founded is None:
        errors[FOUNDING_DATE_FIELD] = NOT_A_DATE
    if organisation.dissolution_date and dissolved is None:
        errors[DISSOLUTION_DATE_FIELD] = NOT_A_DATE
    elif founded and dissolved and dissolved < founded:
        errors[DISSOLUTION_DATE_FIELD] = DISSOLVED_BEFORE_FOUNDED

    # Only IRIs offered in the dropdowns are accepted, so nothing else typed
    # into the request can end up in the store.
    known = {option.iri for option in options}
    parent = organisation.sub_organization_of
    child = organisation.has_sub_organization
    if parent and parent not in known:
        errors[SUB_ORGANIZATION_OF_FIELD] = UNKNOWN_ORGANISATION
    if child and child not in known:
        errors[HAS_SUB_ORGANIZATION_FIELD] = UNKNOWN_ORGANISATION
    elif child and child == parent:
        errors[HAS_SUB_ORGANIZATION_FIELD] = SAME_ORGANISATION
    return errors


def _parse_date(text: str) -> date | None:
    """The date for a ``YYYY-MM-DD`` text, or None if it is empty or not a date."""
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None
