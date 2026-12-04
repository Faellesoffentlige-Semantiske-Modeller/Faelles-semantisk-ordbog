"""Creating, listing and editing agents.

Creating and editing use the same form, ``agent_form.html``, with the same
sections, parsing and validation. Editing fills it from the store and saves
with a delete and an insert in one request.
"""

from __future__ import annotations

from dataclasses import dataclass

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for

from .. import forms
from ..agent_types import (
    AGENT_CLASSES,
    AGENT_TYPES,
    MEMBERS,
    PARENT,
    PART_OF,
    RELATIONS,
    AgentType,
    agent_type_for_class,
    agent_type_for_key,
)
from ..models import AgentForm, AgentOption, FormOptions
from ..relation_types import RELATION_TYPES
from . import current_repository

bp = Blueprint("agents", __name__)

STORE_UNAVAILABLE = "Kunne ikke hente agenterne fra triplestoren"
AGENT_UNAVAILABLE = "Kunne ikke hente agenten fra triplestoren"

# the sections whose dropdowns list existing agents
_AGENT_DROPDOWNS = (PARENT, PART_OF, RELATIONS, MEMBERS)


@bp.route("/opret")
def pick_type():
    """One card per agent type that can be created."""
    return render_template("agent_type_picker.html", agent_types=AGENT_TYPES.values())


@bp.route("/opret/<type_key>", methods=["GET", "POST"])
def opret(type_key: str):
    """The form for a new agent of one type.

    A valid POST stores the agent and shows the form again, empty, with a
    toast naming the agent that was created. There is no redirect, so
    reloading that page asks the browser to post the form again.
    """
    agent_type = agent_type_for_key(type_key)
    if agent_type is None:
        abort(404)

    errors: dict[str, str] = {}
    form = AgentForm()
    created = None  # the agent this request created, for the toast
    repository = current_repository()
    agents, error = _list_agents_for(repository, agent_type)
    options = _options(agent_type, agents)

    if request.method == "POST":
        form = forms.parse_form(agent_type, request.form)
        errors = forms.validate(agent_type, form, options)

        if not errors and error is None:
            try:
                iri = repository.create_agent(agent_type, form)
            except Exception as exc:  # noqa: BLE001 - surface the error in the UI
                current_app.logger.exception("Creating agent failed")
                error = str(exc)
            else:
                created = AgentOption(iri=iri, title=form.title, type=str(agent_type.cls))
                form = AgentForm()  # empty form for the next one
                # now includes the new agent
                agents, error = _list_agents_for(repository, agent_type)
                options = _options(agent_type, agents)

    return _render_form(
        agent_type, form, errors, error, options, mode="create", created=created
    )


@dataclass
class AgentRow:
    """One row of the agent list."""

    agent: AgentOption
    agent_type: AgentType | None  # None for a class the register does not create


@bp.route("/agenter")
def list_agents():
    """Every agent in the register, by name, optionally of one type (?type=<key>)."""
    selected = agent_type_for_key(request.args.get("type", ""))
    repository = current_repository()
    try:
        agents = repository.list_agents([selected.cls] if selected else AGENT_CLASSES)
        error = None
    except Exception:  # noqa: BLE001 - surface the error in the UI
        current_app.logger.exception("Listing agents failed")
        agents, error = [], STORE_UNAVAILABLE

    return render_template(
        "agents.html",
        rows=[AgentRow(agent, agent_type_for_class(agent.type)) for agent in agents],
        agent_types=AGENT_TYPES.values(),
        selected=selected,
        error=error,
    )


@dataclass
class StoredAgent:
    """An existing agent, read from the store for showing or editing."""

    iri: str
    agent_type: AgentType
    form: AgentForm  # the stored values, as the form holds them
    agents: list[AgentOption]  # every agent in the register (for names and dropdowns)

    @property
    def titles(self) -> dict[str, str]:
        """IRI -> name of every agent, for showing links to other agents."""
        return {option.iri: option.title for option in self.agents}


def _read_agent(iri: str) -> tuple[StoredAgent | None, object]:
    """The agent ``iri`` from the store, or (None, the response to send).

    Only an IRI from the register's own list of agents is accepted, so the
    query string can never put anything else into a query; any other IRI is
    a 404. The type comes from the stored agent.
    """
    repository = current_repository()
    try:
        agents = repository.list_agents(AGENT_CLASSES)
    except Exception:  # noqa: BLE001 - surface the error in the UI
        current_app.logger.exception("Listing agents failed")
        return None, _list_with_error(STORE_UNAVAILABLE)

    agent = next((option for option in agents if option.iri == iri), None)
    agent_type = agent_type_for_class(agent.type) if agent else None
    if agent_type is None:
        abort(404)

    try:
        form = repository.get_agent(iri, agent_type)
    except Exception:  # noqa: BLE001 - surface the error in the UI
        # Never an empty page or form instead: saving an empty form would wipe the agent.
        current_app.logger.exception("Reading agent failed")
        return None, _list_with_error(AGENT_UNAVAILABLE)
    return StoredAgent(iri=iri, agent_type=agent_type, form=form, agents=agents), None


@bp.route("/agent")
def vis():
    """An existing agent (?iri=...), read-only: only the fields that have a
    value. "Rediger" opens the same agent in the form."""
    stored, response = _read_agent(request.args.get("iri", ""))
    if stored is None:
        return response
    return render_template(
        "agent_view.html",
        agent_type=stored.agent_type,
        form=stored.form,
        agent_iri=stored.iri,
        titles=stored.titles,
        relation_types={option.iri: option.title for option in RELATION_TYPES},
        saved=request.args.get("gemt") == "1",
    )


@bp.route("/agent/rediger", methods=["GET", "POST"])
def rediger():
    stored, response = _read_agent(request.args.get("iri", ""))
    if stored is None:
        return response
    iri, agent_type = stored.iri, stored.agent_type

    # the agent cannot be its own parent, member or relation target
    options = _options(agent_type, [option for option in stored.agents if option.iri != iri])
    options.own_relations = stored.form.relation_iris
    errors: dict[str, str] = {}
    error = None
    form = stored.form

    if request.method == "POST":
        form = forms.parse_form(agent_type, request.form)
        # "Har underorganisation" is read-only when editing: those triples are
        # stored on the other agents, and delete_agent.rq leaves them alone
        form.has_sub_organization = []
        form.sub_organizations = stored.form.sub_organizations
        errors = forms.validate(agent_type, form, options)

        if not errors:
            try:
                current_repository().update_agent(iri, agent_type, form)
            except Exception as exc:  # noqa: BLE001 - surface the error in the UI
                current_app.logger.exception("Saving agent failed")
                error = str(exc)
            else:
                return redirect(url_for("agents.vis", iri=iri, gemt=1))

    titles = stored.titles
    return _render_form(
        agent_type,
        form,
        errors,
        error,
        options,
        mode="edit",
        agent_iri=iri,
        sub_organizations=[
            AgentOption(iri=child, title=titles.get(child, child), type="")
            for child in form.sub_organizations
        ],
    )


def _render_form(
    agent_type: AgentType,
    form: AgentForm,
    errors: dict[str, str],
    error: str | None,
    options: FormOptions,
    *,
    mode: str,
    created: AgentOption | None = None,
    agent_iri: str = "",
    sub_organizations: list[AgentOption] | None = None,
):
    """``agent_form.html`` for creating (mode "create") or editing (mode "edit")."""
    return render_template(
        "agent_form.html",
        mode=mode,
        agent_type=agent_type,
        form=form,
        errors=errors,
        error=error,
        created=created,
        agent_iri=agent_iri,
        sub_organizations=sub_organizations or [],
        options=options,
        f=forms,  # the input names, as f.LABEL etc.
    )


def _list_with_error(message: str):
    """The agent list with an error, when an agent cannot be edited."""
    return (
        render_template(
            "agents.html",
            rows=[],
            agent_types=AGENT_TYPES.values(),
            selected=None,
            error=message,
        ),
        503,
    )


def _list_agents_for(
    repository, agent_type: AgentType
) -> tuple[list[AgentOption], str | None]:
    """All agents, if the type has a dropdown of agents; and an error message
    if Fuseki failed. A type without such a dropdown reads nothing."""
    if not any(agent_type.has(section) for section in _AGENT_DROPDOWNS):
        return [], None
    try:
        return repository.list_agents(AGENT_CLASSES), None
    except Exception:  # noqa: BLE001 - surface the error in the UI
        current_app.logger.exception("Listing the form's options failed")
        return [], STORE_UNAVAILABLE


def _options(agent_type: AgentType, agents: list[AgentOption]) -> FormOptions:
    """What the type's dropdowns offer, from one list of all agents: each
    dropdown gets the agents of the types it offers."""
    options = FormOptions()
    if agent_type.has(RELATIONS):
        options.relation_types = list(RELATION_TYPES)

    def of_types(types) -> list[AgentOption]:
        wanted = {str(t) for t in types}
        return [agent for agent in agents if agent.type in wanted]

    if agent_type.has(PARENT):
        options.parents = of_types(agent_type.parent_types)
    if agent_type.has(PART_OF):
        options.part_of = of_types(agent_type.part_of_types)
    if agent_type.has(RELATIONS) or agent_type.has(MEMBERS):
        options.agents = agents
    return options
