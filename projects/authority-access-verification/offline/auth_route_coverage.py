"""Offline checks for exact-name IPv4 loopback authentication-route metadata.

No database connection, host configuration, credential or other I/O is used.
Unsupported or ambiguous metadata cannot establish coverage.
"""
import ipaddress
import re

DATABASE_KEYWORDS = frozenset({'all', 'replication', 'sameuser', 'samerole', 'samegroup'})
HOST_TYPES = frozenset({'host', 'hostssl', 'hostnossl', 'hostgssenc', 'hostnogssenc'})


def _literal_name(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z][a-z0-9_]*', value) is not None


def auth_route_gaps(rules, *, production_database, production_roles,
                    scratch_database, scratch_roles):
    """Return conservative gaps for two distinct explicit databases and role sets.

    Rows must be in authentication order. Only exact lowercase ASCII identifiers,
    an exact IPv4 loopback route and unconditional SCRAM rows can prove coverage.
    """
    for name in (production_database, scratch_database):
        if not _literal_name(name) or name in DATABASE_KEYWORDS:
            return ['Unsupported or reserved database name without quoting provenance']
    if production_database == scratch_database:
        return ['Production and scratch database names must be distinct']
    for role_set in (production_roles, scratch_roles):
        if not isinstance(role_set, (list, tuple, set, frozenset)):
            return ['Required roles must be explicit name collections']
        if any(not _literal_name(role) or role == 'all' for role in role_set):
            return ['Unsupported or ambiguous required role name']
    if not isinstance(rules, (list, tuple)) or not rules or not production_roles:
        return ['No parsed authentication rules or production roles']
    required = {'type', 'database', 'user_name', 'address', 'netmask',
                'auth_method', 'error', 'auth_options_present'}
    for row in rules:
        if not isinstance(row, dict) or not required.issubset(row):
            return ['Missing required authentication metadata fields']
        if row['error'] is not None:
            return ['PostgreSQL reports an invalid authentication rule']
        if not isinstance(row['type'], str) or not isinstance(row['auth_method'], str):
            return ['Unsupported authentication metadata value types']
        for field in ('database', 'user_name'):
            if not isinstance(row[field], (list, tuple)) or any(not isinstance(v, str) for v in row[field]):
                return ['Authentication token fields must be string arrays']
        if any(row[field] is not None and not isinstance(row[field], str) for field in ('address', 'netmask')):
            return ['Address and netmask must be text or null']
        if not isinstance(row['auth_options_present'], bool):
            return ['Authentication option presence must be an explicit boolean']
    pairs = [(role, production_database) for role in sorted(set(production_roles))]
    pairs += [(role, scratch_database) for role in sorted(set(scratch_roles))]
    gaps = []
    for role, database in pairs:
        covered = False
        problem = None
        for row in rules:
            kind = row.get('type')
            if kind == 'local':
                continue
            if kind not in HOST_TYPES:
                problem = 'Unsupported connection type before covering rule'
                break
            users = row.get('user_name') or []
            ambiguous_users = any(not _literal_name(v) or v == 'all' for v in users)
            if role not in users and not ambiguous_users:
                continue
            address = row.get('address') or ''
            mask = row.get('netmask')
            try:
                if ipaddress.ip_address(address).version == 6:
                    continue
                if not mask:
                    problem = 'Missing or unproven IPv4 netmask'
                    break
                network = ipaddress.ip_network(address + ('/' + mask if mask else ''), strict=False)
                if ipaddress.ip_address('127.0.0.1') not in network:
                    continue
            except ValueError:
                problem = 'Unproven host expression before covering rule'
                break
            databases = row.get('database') or []
            if any(not _literal_name(v) or v in DATABASE_KEYWORDS for v in databases):
                problem = 'Unproven database expression before covering rule'
                break
            if database not in databases:
                continue
            if ambiguous_users:
                problem = 'Unproven user expression before covering rule'
                break
            if row.get('auth_options_present') is not False:
                problem = 'Missing, present or unproven authentication options'
                break
            if kind != 'host' or row.get('auth_method') != 'scram-sha-256' or str(network) != '127.0.0.1/32':
                problem = 'Earlier matching rule is not an exact loopback SCRAM route'
                break
            covered = True
            break
        if not covered:
            gaps.append(role + ' -> ' + database + ': ' + (problem or 'No covering route'))
    return gaps
