"""Where the facts come from: CSV rows mapped onto the schema."""

from pathlib import Path

from pandas import read_csv

from .schema import AccessRequest, Column, Person, Role, Table, model

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

role_rows = model.data(read_csv(DATA_DIR / "roles.csv"))
model.define(
    role := Role.new(role_id=role_rows["role_id"]),
    role.name(role_rows["role_name"]),
    role.pii_cleared(role_rows["pii_cleared"]),
)

person_rows = model.data(read_csv(DATA_DIR / "people.csv"))
model.define(
    person := Person.new(person_id=person_rows["person_id"]),
    person.name(person_rows["person_name"]),
)

table_rows = model.data(read_csv(DATA_DIR / "tables.csv"))
model.define(
    table := Table.new(table_id=table_rows["table_id"]),
    table.name(table_rows["table_name"]),
)

column_rows = model.data(read_csv(DATA_DIR / "columns.csv"))
model.define(
    column := Column.new(column_id=column_rows["column_id"]),
    column.name(column_rows["column_name"]),
    column.is_pii(column_rows["is_pii"]),
    column.in_table(Table.lookup(table_id=column_rows["table_id"])),
)

person_role_rows = model.data(read_csv(DATA_DIR / "person_roles.csv"))
model.define(
    Person.lookup(person_id=person_role_rows["person_id"]).has_role(
        Role.lookup(role_id=person_role_rows["role_id"]),
    )
)

role_grant_rows = model.data(read_csv(DATA_DIR / "role_grants.csv"))
model.define(
    Role.lookup(role_id=role_grant_rows["role_id"]).grants_access_to(
        Column.lookup(column_id=role_grant_rows["column_id"]),
    )
)

access_request_rows = model.data(read_csv(DATA_DIR / "access_requests.csv"))
model.define(
    request := AccessRequest.new(request_id=access_request_rows["request_id"]),
    request.status(access_request_rows["status"]),
    request.requested_at(access_request_rows["requested_at"]),
    request.requested_by(Person.lookup(person_id=access_request_rows["person_id"])),
    request.requests_column(Column.lookup(column_id=access_request_rows["column_id"])),
)
