# Verifying delegated access

A delegation can be verified by checking the effective identity, permitted operations, data attribution, persistence and recovery of each receiving account. Record the original account's permitted scope before changing access. Include schema privileges, table and function privileges, defaults and application-level access rules in the comparison.

Use the same original constraints for every receiving account. Identify the coordinator responsible for configuration changes and collect independent results from the people operating the affected accounts. Keep approval to change access, approval to save a commit and approval to publish it as separate recorded decisions.

## Identity and attribution

Connect through each operator's own configured account. Confirm the authenticated session identity and database before testing an operation. A shared read-only connection can establish service availability. Tests of an operator's own access require a connection authenticated as that operator.

When a current display name shares a stable identity with historical records, an explicitly recorded login mapping can preserve historical attribution. Verify that its effective time, stable identity and current login survive recovery. Reject missing or ambiguous mappings. Preserve the original source identifiers and recorded authors.

## Synthetic acceptance checks

Create a dedicated test scope with a small synthetic byte sequence. Pin its length and cryptographic hash. Give the test scope the permissions needed for the acceptance exercise.

Run the following checks through each affected account.

1. Read the current registry through that account's connection.
2. Submit a synthetic candidate and retrieve its complete original bytes.
3. Confirm the resulting record's stable identity and authenticated recorder.
4. Find the candidate through the same account's connection.
5. Repeat the same request and verify that it returns the same record.
6. Record a synthetic acknowledgement and verify its identity and recorder.
7. Attempt a caller-supplied identity override and verify rejection.
8. Attempt a direct modification outside the documented interface and verify rejection.
9. Verify that an explicitly denied test scope remains denied.
10. Remove or roll back transient test changes and verify their absence.

Use a separate savepoint for each expected database error so that a rejected operation does not invalidate the remaining test transaction. Ensure that the client supports the transaction structure used by the test. A helper that commits its own transaction needs a test plan that accounts for those durable writes.

An original-file registrar can also be checked with a synthetic file. Verify exact byte recovery, repeat-receipt behavior, version reuse and the recorder on the new receipt. A reused version may retain an earlier creator while the new receipt records the current operator. Check each field according to its meaning.

Run the original account's regression checks after changing recipient access. Compare against the captured permission baseline and repeat the account's smallest permitted operation.

## Recovery

Pin every recovery input by byte length and hash. A main snapshot and a separate identity mapping form a recovery set when both are required to reconstruct access. Verify every preserved object hash and compare the restored table counts and identity fields with the fixed inputs.

Restore into an isolated database. Have the receiving operator connect to that database with their own account and repeat read, submit, acknowledgement, rejection and rollback checks. Database privileges, authentication rules and client credential matching all affect that connection. Confirm the actual connection in addition to inspecting its configuration.

After testing, remove the isolated database and any temporary connection entry. Confirm database absence and restoration of the prior connection configuration.

## Evidence and publication

Keep an operation result tied to the exact code and configuration version that produced it. Preserve failed attempts with their causes and link the corrected version to its successful retry. Synthetic relational tests, parser checks, live database exercises and recovery tests each establish different facts.

For external services, record the operation actually exercised. A readiness response, a remote file read, a delivery acceptance and a newly deployed version have distinct outcomes. Any remaining delivery or deployment checks should identify the specific authorized task that will exercise them.

Publish reusable instructions and synthetic tests after reviewing their actual contents. Keep account mappings, private conversation references, real data, credentials, authentication configuration and environment-specific execution receipts in private storage. Inspect the exact staged change and its base before saving it. Confirm the publication destination and the included history before an approved push.
