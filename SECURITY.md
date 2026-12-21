# Security Policy

TapIn handles player accounts, gameplay footage, coaching history, and payment-related workflows. Protecting player privacy and business credentials is a release requirement.

## Reporting a vulnerability

Please do not publish credentials, personal data, private gameplay footage, or exploitable vulnerability details in a public issue. Use GitHub's private vulnerability reporting / Security Advisories for this repository when available. If private reporting is unavailable, contact the repository owner privately through a verified channel.

## Handling requirements

- Never commit API keys, access tokens, passwords, signing keys, database files, backups, uploaded clips, or customer exports.
- Store secrets only in the hosting provider's secret/environment settings. Rotate any credential suspected of exposure.
- Do not expose private customer data in logs, analytics, error messages, test fixtures, or public demos.
- Require authentication and server-side authorization before accessing player accounts, saved clips, reviews, or account-specific usage.
- Enforce upload size/type limits, request throttling, and ownership checks on the server.
- Keep payment status authoritative on the server; verify Stripe webhook signatures before granting paid entitlements.
- Back up production data and test restoration before making schema or storage changes.
- Review dependency updates and security findings before production releases.
- Keep demo features and sample data clearly separated from real customer functionality.

## Release safety

Changes affecting authentication, payments, storage, uploads, or customer data must be tested outside production first. Do not deploy a migration or destructive change without a verified backup and a rollback plan.
