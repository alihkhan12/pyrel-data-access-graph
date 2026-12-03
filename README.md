# PyRel data-access graph

A small [PyRel](https://docs.relational.ai/) semantic model: people hold
roles, roles are granted access to table columns, and some columns hold
PII. An access-request log connects people to the columns they've asked
for. The model derives (1) who can *actually* reach a column through
their roles, and (2) which pending requests for PII the requester's role
doesn't already cover -- the ones a reviewer needs to look at.

It's a synthetic-data stand-in for a real access-governance question:
"did we just hand someone a column they were never granted?"

## Status -- what has and hasn't run

- **Has run, on this machine, against the code in this repo:** `pip install
  relationalai`, the schema in [`model/schema.py`](model/schema.py), the
  data load in [`model/source.py`](model/source.py), the two derived rules
  in [`model/rules.py`](model/rules.py), and both query scripts. The
  "Verified output" section below is pasted straight from that run, not
  hand-written.
- **How it ran:** locally, with no Snowflake account, using PyRel's own
  direct-SQL compiler pointed at an in-memory DuckDB connection instead of
  Snowflake (`raiconfig.yaml` in this repo, `compiler.optimization:
  aggressive`). This is real code inside the installed `relationalai`
  package, not a stub -- but it's an internal path the library doesn't yet
  document as a supported way to run PyRel (one of its own config comments
  marks the DuckDB connection type as unreleased). See "How this was run"
  below for how I found it and the one bug it has.
- **Has *not* run:** deployment to an actual Snowflake account with the
  RelationalAI Native App installed. That's the officially supported path
  (`rai models deploy`, see [`raiconfig.snowflake.yaml.example`](raiconfig.snowflake.yaml.example)),
  and it needs a Snowflake account with the Native App installed, which I
  don't have set up. Until that happens, don't read this repo as proof the
  model deploys to Snowflake -- only that the model and its logic are real,
  installed-library PyRel, and that the two rules compute the right answer
  on the synthetic data.

## The model

```
Person --has_role--> Role --grants_access_to--> Column --in_table--> Table
  |                                                 ^
  +----------------------+                          |
                         AccessRequest --requests_column
  AccessRequest --requested_by--> Person
```

- **Role**: `name`, `pii_cleared`
- **Person**: `name`, `has_role -> Role`
- **Table**: `name`
- **Column**: `name`, `is_pii`, `in_table -> Table`
- **Role.grants_access_to -> Column**
- **AccessRequest**: `status`, `requested_at`, `requested_by -> Person`, `requests_column -> Column`

Synthetic data ([`data/`](data/)): 4 roles (Viewer, Analyst, PII Analyst,
Admin), 4 people, 2 tables, 5 columns (2 of them PII: `email`, `phone`),
and 6 access requests, two of which are pending requests for PII that the
requester's role doesn't grant.

### Rule 1 -- effective access ([`model/rules.py`](model/rules.py))

```python
model.where(
    person.has_role(role),
    role.grants_access_to(column),
).define(person.can_access(column))
```

A person can reach a column if *some* role they hold is granted that
column -- a two-hop walk of the Person -> Role -> Column graph.

### Rule 2 -- flagged request

```python
model.where(
    request.status == "pending",
    request.requested_by(requester),
    request.requests_column(requested_column),
    requested_column.is_pii == True,
    model.not_(requester.can_access(requested_column)),
).define(FlaggedRequest(request))
```

A pending request for a PII column is flagged if the requester has no
role that already grants it -- i.e. it builds on Rule 1.

## Running it

```bash
pip install relationalai pandas
python query_effective_access.py
python query_flagged_requests.py
```

Both scripts pick up `raiconfig.yaml` in this directory automatically (no
Snowflake credentials needed) and load the model fresh from the CSVs in
`data/` each run.

## Verified output

Row order isn't guaranteed (neither query sorts), so re-running may print
the same rows in a different order. The rows themselves were the same
across every run while building this.

`python query_effective_access.py`:

```
          PERSON       COLUMN  IS_PII
0     Bob Carter        total   False
1   Alice Nguyen  signup_date   False
2     Carol Diaz        total   False
3     Carol Diaz  signup_date   False
4   Alice Nguyen        total   False
5    Dave Okafor        phone    True
6    Dave Okafor  signup_date   False
7     Carol Diaz     order_id   False
8   Alice Nguyen     order_id   False
9   Alice Nguyen        phone    True
10   Dave Okafor        total   False
11   Dave Okafor        email    True
12    Bob Carter  signup_date   False
13  Alice Nguyen        email    True
14    Bob Carter     order_id   False
15   Dave Okafor     order_id   False
```

`python query_flagged_requests.py`:

```
REQUEST_ID  STATUS REQUESTED_AT     PERSON COLUMN
       AR2 pending   2026-11-03 Bob Carter  email
       AR3 pending   2026-11-04 Carol Diaz  phone
```

Bob (Analyst) and Carol (Viewer) each have a pending request for a PII
column their role doesn't grant -- Alice's and Dave's PII requests aren't
flagged because their roles (PII Analyst, Admin) already cover it, and
Carol's other PII request (`AR6`) isn't flagged because it's already
`denied`, not `pending`.

## How this was run, and the one bug in that path

`relationalai` 2.4.0 ships a `DuckDBConnection` (`relationalai/config/connections/duckdb.py`),
but by default `Model` routes queries to an executor that requires the
RelationalAI Native App running in Snowflake -- pointing it at DuckDB
raises `NotImplementedError: No LQP engine for connection type
'DuckDBConnection'`. Separately, the library also has a `DirectSqlExecutor`
that *does* support a DuckDB backend, selected when `compiler.optimization:
aggressive` is set together with a `deployment:` block (see `raiconfig.yaml`
in this repo) -- but a comment on `DuckDBConnection` itself marks that
combination as not yet released (`# TODO: uncomment when we release
deploy-mode`). I used it anyway, to see the model's actual output rather
than claim an untested one, and I'm not presenting it as how PyRel is
meant to be run day to day.

That path has a real bug worth noting if you build on this: a single
query that selects two *different* relationships off the same source
entity (e.g. `AccessRequest.requested_by` and `AccessRequest.requests_column`
together) can cross-join whenever two rows share a target value -- for
example two requests that both name the `email` column. Querying each
relationship on its own is correct (verified above), so
[`query_flagged_requests.py`](query_flagged_requests.py) runs the two
relationships as separate queries and joins the results in pandas, with
a comment explaining why. The rule logic itself (`model.where(...).define(...)`)
isn't affected -- concept membership is a yes/no per entity, not a
column projection, and selecting a single column at a time (e.g. just
`request_id`) confirms `FlaggedRequest` resolves to exactly `{AR2, AR3}`
independent of the projection bug.

## Deploying to Snowflake

The supported way to run a PyRel model is to deploy it to a Snowflake
account with the RelationalAI Native App installed
([Set up RelationalAI in Snowflake](https://docs.relational.ai/deploy/setup/snowflake-setup)),
then run:

```bash
cp raiconfig.snowflake.yaml.example raiconfig.yaml  # fill in your account
rai models deploy --path model
python query_effective_access.py   # now reads from the deployed Snowflake views
```

I haven't done this myself -- it needs a Snowflake account with the
Native App installed, which I don't currently have.
