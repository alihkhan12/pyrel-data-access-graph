"""What things are: concepts, properties, and relationships.

This models a data-access-request graph: people hold roles, roles are
granted access to columns, and some columns hold PII. An access request
connects a person to the column they want.
"""

from relationalai.semantics import Bool, Model, String

model = Model("DataAccessGraph")

Role = model.Concept("Role", identify_by={"role_id": String})
Role.name = model.Property(f"{Role} has {String:name}")
Role.pii_cleared = model.Property(f"{Role} has pii_cleared {Bool:pii_cleared}")

Person = model.Concept("Person", identify_by={"person_id": String})
Person.name = model.Property(f"{Person} has {String:name}")
Person.has_role = model.Relationship(f"{Person} has_role {Role}")

Table = model.Concept("Table", identify_by={"table_id": String})
Table.name = model.Property(f"{Table} has {String:name}")

Column = model.Concept("Column", identify_by={"column_id": String})
Column.name = model.Property(f"{Column} has {String:name}")
Column.is_pii = model.Property(f"{Column} has is_pii {Bool:is_pii}")
Column.in_table = model.Relationship(f"{Column} in_table {Table}")

Role.grants_access_to = model.Relationship(f"{Role} grants_access_to {Column}")

AccessRequest = model.Concept("AccessRequest", identify_by={"request_id": String})
AccessRequest.status = model.Property(f"{AccessRequest} has {String:status}")
AccessRequest.requested_at = model.Property(f"{AccessRequest} requested_at {String:requested_at}")
AccessRequest.requested_by = model.Relationship(f"{AccessRequest} requested_by {Person}")
AccessRequest.requests_column = model.Relationship(f"{AccessRequest} requests_column {Column}")
