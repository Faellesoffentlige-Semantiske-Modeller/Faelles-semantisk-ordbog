"""The shapes that cross the repository/view boundary.

Dataclasses rather than dicts: Jinja renders an unknown dict key as an empty
string, so a typo in a template silently blanks the field instead of failing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

@dataclass
class OrganisationForm:
    """The values typed into the "Opret organisation" form.

    Built by the view from ``request.form`` so the upload code never sees a
    Flask request object. All values are stripped strings; ``""`` means the
    field was left empty. Dates are ``YYYY-MM-DD`` (the format of
    ``<input type="date">``, and of ``xsd:date``).
    """

    # rdfs:label, required, no language tag
    label: str = ""
    # skos:prefLabel, 1..*: Danish is required, English optional
    pref_label_da: str = ""
    pref_label_en: str = ""
    # skos:altLabel, 0..*: one value and its language ("da" or "en") for now
    alt_label: str = ""
    alt_label_lang: str = "da"
    # dcterms:description, 0..*
    description_da: str = ""
    description_en: str = ""
    # schema:foundingDate / schema:dissolutionDate, 0..1 each
    founding_date: str = ""
    dissolution_date: str = ""
    # IRIs of existing organisations, "" when none is chosen. Each link is
    # stored in both directions (org:subOrganizationOf and
    # org:hasSubOrganization), as in the example data.
    sub_organization_of: str = ""  # the new organisation is under this one
    has_sub_organization: str = ""  # this one is under the new organisation


@dataclass
class OrganisationOption:
    """An existing organisation as an option in a dropdown."""

    iri: str
    title: str
