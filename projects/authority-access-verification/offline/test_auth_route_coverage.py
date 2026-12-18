"""Synthetic exact-name contract checks; no host service or private input."""
import ast
import inspect
import unittest
import auth_route_coverage as module
from auth_route_coverage import auth_route_gaps

PRODUCTION = 'app_records'
SCRATCH = 'scratch_example'
CONFIG = dict(production_database=PRODUCTION,
              production_roles=['reader_example', 'writer_example', 'other_writer'],
              scratch_database=SCRATCH,
              scratch_roles=['reader_example', 'writer_example', 'operator_example'])


def row(users, database, method='scram-sha-256', kind='host', address='127.0.0.1', mask='255.255.255.255'):
    return dict(type=kind, user_name=users, database=database, auth_method=method,
                address=address, netmask=mask, error=None, auth_options_present=False)


def rules():
    return [row(['reader_example', 'writer_example'], [PRODUCTION]),
            row(['reader_example', 'writer_example'], [SCRATCH]),
            row(['other_writer'], [PRODUCTION]),
            row(['operator_example'], [SCRATCH])]


class ExactRouteTests(unittest.TestCase):
    def check(self, rows):
        return auth_route_gaps(rows, **CONFIG)

    def test_explicit_split_rows_cover_two_purposes(self):
        self.assertEqual(self.check(rules()), [])

    def test_single_exact_row_can_cover_both_databases(self):
        self.assertEqual(self.check([row(['reader_example', 'writer_example', 'other_writer', 'operator_example'], [PRODUCTION, SCRATCH])]), [])

    def test_production_only_role_need_not_connect_to_scratch(self):
        self.assertEqual(self.check(rules()), [])

    def test_missing_production_role_reports_gap(self):
        self.assertTrue(any('other_writer -> ' + PRODUCTION in x for x in self.check([r for r in rules() if 'other_writer' not in r['user_name']])))

    def test_missing_scratch_role_reports_gap(self):
        self.assertTrue(any('operator_example -> ' + SCRATCH in x for x in self.check(rules()[:-1])))

    def test_same_database_for_two_purposes_is_rejected(self):
        self.assertTrue(auth_route_gaps(rules(), **dict(CONFIG, scratch_database=PRODUCTION)))

    def test_earlier_reject_blocks_later_allow(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], 'reject')] + rules()))

    def test_earlier_trust_does_not_prove_scram(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], 'trust')] + rules()))

    def test_later_reject_does_not_override_first_match(self):
        self.assertEqual(self.check(rules() + [row(['writer_example'], [PRODUCTION], 'reject')]), [])

    def test_explicit_other_database_does_not_match(self):
        self.assertEqual(self.check([row(['writer_example'], ['different_database'], 'reject')] + rules()), [])

    def test_regex_database_before_allow_is_unproven(self):
        self.assertTrue(self.check([row(['writer_example'], ['/^app_.*$'], 'reject')] + rules()))

    def test_quoted_regex_projection_cannot_establish_scratch_coverage(self):
        cfg = dict(production_database=PRODUCTION, production_roles=['writer_example'],
                   scratch_database='sandbox_trial', scratch_roles=['writer_example'])
        rows = [row(['writer_example'], [PRODUCTION]),
                row(['writer_example'], ['/^sandbox_[a-z0-9_]+$'])]
        self.assertTrue(auth_route_gaps(rows, **cfg))

    def test_quoted_regex_with_trailing_delimiter_is_unproven(self):
        self.assertTrue(self.check([row(['writer_example'], ['/^scratch_.*$/'])] + rules()))

    def test_prior_regex_reject_for_role_absent_from_scratch_is_unproven(self):
        cfg = dict(production_database='sandbox_main', production_roles=['production_only'],
                   scratch_database='sandbox_trial', scratch_roles=['reader_example'])
        rows = [row(['production_only'], ['/^sandbox_[a-z0-9_]+$'], 'reject'),
                row(['production_only'], ['sandbox_main']),
                row(['reader_example'], ['sandbox_trial'])]
        self.assertTrue(auth_route_gaps(rows, **cfg))

    def test_two_distinct_names_can_share_spelling_prefix(self):
        cfg = dict(production_database='sandbox_main', production_roles=['reader_example'],
                   scratch_database='sandbox_trial', scratch_roles=['reader_example'])
        self.assertEqual(auth_route_gaps([row(['reader_example'], ['sandbox_main', 'sandbox_trial'])], **cfg), [])

    def test_user_regex_is_unproven(self):
        self.assertTrue(self.check([row(['/^writer_.*$'], [PRODUCTION])] + rules()))

    def test_user_group_is_unproven(self):
        self.assertTrue(self.check([row(['+team_example'], [PRODUCTION])] + rules()))

    def test_user_file_reference_is_unproven(self):
        self.assertTrue(self.check([row(['@roles_example'], [PRODUCTION])] + rules()))

    def test_database_file_reference_is_unproven(self):
        self.assertTrue(self.check([row(['writer_example'], ['@databases_example'])] + rules()))

    def test_user_all_row_is_unproven(self):
        self.assertTrue(self.check([row(['all'], [PRODUCTION])] + rules()))

    def test_database_all_row_is_unproven(self):
        self.assertTrue(self.check([row(['writer_example'], ['all'])] + rules()))

    def test_database_special_tokens_cannot_be_requested(self):
        for value in ['all', 'replication', 'sameuser', 'samerole', 'samegroup']:
            for field in ['production_database', 'scratch_database']:
                with self.subTest(value=value, field=field):
                    self.assertTrue(auth_route_gaps(rules(), **dict(CONFIG, **{field: value})))

    def test_role_all_cannot_be_required(self):
        for field in ['production_roles', 'scratch_roles']:
            with self.subTest(field=field):
                self.assertTrue(auth_route_gaps(rules(), **dict(CONFIG, **{field: ['all']})))

    def test_database_special_tokens_in_rules_are_unproven(self):
        for value in ['replication', 'sameuser', 'samerole', 'samegroup']:
            with self.subTest(value=value):
                self.assertTrue(self.check([row(['writer_example'], [value])] + rules()))

    def test_conditional_host_types_are_not_unconditional_coverage(self):
        for kind in ['hostssl', 'hostnossl', 'hostgssenc', 'hostnogssenc']:
            with self.subTest(kind=kind):
                self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], kind=kind)] + rules()))

    def test_hostname_is_unproven(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], address='localhost', mask=None)] + rules()))

    def test_broad_ipv4_route_is_not_exact_loopback(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], address='0.0.0.0', mask='0.0.0.0')] + rules()))

    def test_ipv6_cannot_cover_or_shadow_ipv4_profile(self):
        self.assertEqual(self.check([row(['writer_example'], [PRODUCTION], address='::1', mask='ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff')] + rules()), [])

    def test_local_socket_rule_does_not_cover_ipv4(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], kind='local')]))

    def test_unknown_connection_type_closes_proof(self):
        self.assertTrue(self.check([row(['writer_example'], [PRODUCTION], kind='unsupported')] + rules()))

    def test_reported_parse_error_closes_proof(self):
        entries = rules()
        entries[0]['error'] = 'synthetic parse failure'
        self.assertTrue(self.check(entries))

    def test_unsupported_requested_names_and_role_collections(self):
        for delta in [dict(production_database='bad name'), dict(scratch_database='/^example$'),
                      dict(production_roles='writer_example'), dict(scratch_roles=['+group_example'])]:
            with self.subTest(delta=delta):
                self.assertTrue(auth_route_gaps(rules(), **dict(CONFIG, **delta)))

    def test_empty_inputs_do_not_prove_production_coverage(self):
        self.assertTrue(self.check([]))
        self.assertTrue(auth_route_gaps(rules(), **dict(CONFIG, production_roles=[])))

    def test_removed_family_api_is_not_silently_accepted(self):
        with self.assertRaises(TypeError):
            auth_route_gaps(rules(), production_database=PRODUCTION,
                            production_roles=['writer_example'], scratch_prefix='sandbox_',
                            scratch_roles=['writer_example'])

    def test_checker_module_has_no_host_or_network_io_calls(self):
        for node in ast.walk(ast.parse(inspect.getsource(module))):
            if isinstance(node, ast.Import):
                self.assertTrue(all(item.name in {'ipaddress', 're'} for item in node.names))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, {'open', 'exec', 'eval', 'compile', '__import__'})


class AuthenticationOptionTests(unittest.TestCase):
    def test_missing_options_projection_cannot_prove_coverage(self):
        entries = rules()
        del entries[0]['auth_options_present']
        self.assertTrue(auth_route_gaps(entries, **CONFIG))

    def test_present_options_cannot_prove_no_additional_conditions(self):
        entries = rules()
        entries[0]['auth_options_present'] = True
        self.assertTrue(auth_route_gaps(entries, **CONFIG))

    def test_non_boolean_flags_are_not_false(self):
        for value in [None, 0, 'false', [], {}]:
            with self.subTest(value=value):
                entries = rules()
                entries[0]['auth_options_present'] = value
                self.assertTrue(auth_route_gaps(entries, **CONFIG))

    def test_explicit_no_options_projection_covers_profile(self):
        entries = rules()
        self.assertTrue(all(r['auth_options_present'] is False for r in entries))
        self.assertEqual(auth_route_gaps(entries, **CONFIG), [])


class ProjectionShapeTests(unittest.TestCase):
    def test_every_declared_metadata_field_is_required(self):
        for key in ['type', 'database', 'user_name', 'address', 'netmask',
                    'auth_method', 'error', 'auth_options_present']:
            with self.subTest(key=key):
                entries = rules()
                del entries[0][key]
                self.assertTrue(auth_route_gaps(entries, **CONFIG))

    def test_token_fields_must_be_arrays(self):
        for field in ['database', 'user_name']:
            with self.subTest(field=field):
                entries = rules()
                entries[0][field] = entries[0][field][0]
                self.assertTrue(auth_route_gaps(entries, **CONFIG))

    def test_no_implicit_ipv4_host_mask(self):
        for value in [None, '']:
            with self.subTest(value=value):
                entries = rules()
                entries[0]['netmask'] = value
                self.assertTrue(auth_route_gaps(entries, **CONFIG))


if __name__ == '__main__':
    unittest.main()
