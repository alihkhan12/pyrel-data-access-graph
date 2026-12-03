"""Derived logic: who can actually reach a column, and which pending
requests for PII the requester's role does not already cover.
"""

from .schema import AccessRequest, Column, Person, Role, model

# Rule 1 — effective access: a person can reach a column if some role they
# hold is granted that column. This walks the Person -> Role -> Column graph.
Person.can_access = model.Relationship(f"{Person} can_access {Column}")

_person = Person.ref()
_role = Role.ref()
_column = Column.ref()
model.where(
    _person.has_role(_role),
    _role.grants_access_to(_column),
).define(_person.can_access(_column))

# Rule 2 — flagged request: a pending request for a PII column where the
# requester has no role that already grants it. These are the requests a
# reviewer needs to look at.
FlaggedRequest = model.Concept("FlaggedRequest", extends=[AccessRequest])

_request = AccessRequest.ref()
_requester = Person.ref()
_requested_column = Column.ref()
model.where(
    _request.status == "pending",
    _request.requested_by(_requester),
    _request.requests_column(_requested_column),
    _requested_column.is_pii == True,  # noqa: E712
    model.not_(_requester.can_access(_requested_column)),
).define(FlaggedRequest(_request))
