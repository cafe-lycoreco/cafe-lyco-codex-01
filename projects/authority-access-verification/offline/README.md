# Offline exact-name authentication-route checks

This standard-library utility inspects a caller-supplied projection of parsed
PostgreSQL HBA metadata. It detects gaps in one deliberately limited profile:

- Two distinct, explicit database names, one production and one scratch database.
- Separate explicitly named role sets for those two databases.
- IPv4 TCP to `127.0.0.1/32`, `host`, `scram-sha-256`, and explicitly
  confirmed absence of additional authentication options.
- Authentication order: an earlier unsafe or unproven potential match closes the
  check; a later allow cannot replace it. Split exact-name rows are supported.

All supported database and role names are lowercase ASCII identifiers. Database
special tokens `all`, `replication`, `sameuser`, `samerole` and `samegroup`, and a
required role named `all`, are rejected. There is no scratch prefix, family or
regular-expression API and no broad-database operator exception. Only the one
explicit `scratch_database` is checked.

The selected metadata fields do not preserve quoting provenance. Encountered
keyword, regex, role-group and external-reference expressions are therefore
unproven when they could precede a covering route. A quoted literal can differ
from a keyword or regex interpretation; this checker does not guess which was
intended. Some valid real configurations are deliberately outside its supported
profile and will report gaps.

## Run the synthetic tests

Python 3.9 or newer, with no third-party packages, server or private files:

```sh
python3 -B -m unittest discover -s . -p 'test_auth_route_coverage.py' -v
```

## Interface

```python
from auth_route_coverage import auth_route_gaps

gaps = auth_route_gaps(
    parsed_rules,
    production_database="app_records",
    production_roles=["reader_example", "writer_example"],
    scratch_database="scratch_example",
    scratch_roles=["reader_example", "writer_example"],
)
```

Each row uses `type`, `database` (list), `user_name` (list), `address`, `netmask`,
`auth_method`, `error` and `auth_options_present`. Supply the parsed authentication
order, such as `rule_number`. The input provider must derive the strict boolean
`auth_options_present` from the real `options` array; for example, a trusted
projection can use `coalesce(cardinality(options), 0) > 0`. Keep raw option values
out of this projection because they can contain sensitive data. Only an explicit
boolean `false` can establish the no-additional-options part of this profile. A
missing, true or non-boolean flag cannot establish coverage. The declared input
fields are mandatory; token fields must be string arrays. A numeric IPv4 row
needs an explicit netmask rather than an inferred host mask. This module
does not fetch or parse a real HBA file.

An empty result covers only the declared offline metadata profile. It is not a
live authentication, permission, or delivery test. Conditional SSL/GSS rules,
hostnames and unproven expressions are unsupported. IPv6 rows do not establish
IPv6 coverage. Input token arrays are expected to follow the parsed-view shape.
This is not a complete HBA parser, installer, migration or restoration service.
It never writes host configuration, reloads a server, creates roles, reads
credentials or connects to a database. Fixtures use only fictitious names.

## References and evidence boundary

[PostgreSQL 18 HBA documentation](https://www.postgresql.org/docs/18/auth-pg-hba-conf.html)
explains quoting and first-match behavior. The
[parsed-rule view](https://www.postgresql.org/docs/18/view-pg-hba-file-rules.html)
reports current file contents, rather than proving what a server last loaded.
A real scoped login and operation test remains a separate acceptance step.
