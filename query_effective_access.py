"""Query 1: who can actually reach which column, via their roles.

Walks Person -[has_role]-> Role -[grants_access_to]-> Column, which is
exactly the Person.can_access rule defined in model/rules.py.
"""

from model import Column, Person, model

person = Person.ref()
column = Column.ref()

(
    model.where(person.can_access(column))
    .select(
        person.name.alias("person"),
        column.name.alias("column"),
        column.is_pii.alias("is_pii"),
    )
    .inspect()
)
