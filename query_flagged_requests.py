"""Query 2: pending requests for PII that the requester's role doesn't
already cover (model/rules.py's FlaggedRequest).

Implementation note: this script's local backend (PyRel's direct-SQL
compiler pointed at an in-memory DuckDB connection via raiconfig.yaml --
see README.md's "How this was run" section) mis-joins a single query that
selects two different relationships off the same source entity at once
(e.g. FlaggedRequest.requested_by and FlaggedRequest.requests_column
together produce a cross join when two requests share a target column).
Each relationship is therefore queried on its own -- which this backend
answers correctly -- and the results are joined on request_id in pandas.
This is a workaround for that backend, not a limitation of the model or
of PyRel's rule logic itself.
"""

from model import Column, FlaggedRequest, Person, model

flagged = FlaggedRequest.ref()

base = model.where(flagged).select(
    flagged.request_id.alias("request_id"),
    flagged.status.alias("status"),
    flagged.requested_at.alias("requested_at"),
).to_df()

flagged_p = FlaggedRequest.ref()
person = Person.ref()
by_person = model.where(flagged_p.requested_by(person)).select(
    flagged_p.request_id.alias("request_id"),
    person.name.alias("person"),
).to_df()

flagged_c = FlaggedRequest.ref()
column = Column.ref()
by_column = model.where(flagged_c.requests_column(column)).select(
    flagged_c.request_id.alias("request_id"),
    column.name.alias("column"),
).to_df()

result = base.merge(by_person, on="REQUEST_ID").merge(by_column, on="REQUEST_ID")
print(result.to_string(index=False))
