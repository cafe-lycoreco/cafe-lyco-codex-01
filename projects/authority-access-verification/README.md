# Authority access verification

This project contains reusable guidance and synthetic checks for verifying delegated access. A delegation record, a working login, an attributed write, and a successful restore are separate facts.

- [Verification guide](verification-guide.md): own-account acceptance, attribution, recovery and publication boundaries.
- [Offline authentication-route coverage](offline/README.md): a limited checker for supplied, parsed PostgreSQL HBA metadata, with synthetic tests.

The code here does not grant access, change authentication settings, connect to a server, or store operational evidence. Real identity mappings, credentials, running configuration, original records and acceptance receipts stay in private storage. Apply the guide only within the current authorization and stop conditions of a specific task.
