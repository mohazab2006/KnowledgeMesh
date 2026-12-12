# Security Policy

## Supported versions

KnowledgeMesh has no releases yet. Security fixes go to the `main` branch.

## Reporting a vulnerability

**Please don't report security problems in public issues, pull requests or discussions.**

Report them privately through GitHub instead:

1. Go to the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Describe the problem, how to reproduce it, and what an attacker could do with it.

You should get a reply within a week. Once the problem is confirmed, we'll work on a fix, keep
you updated, and credit you in the fix unless you'd rather stay anonymous.

## What counts

Examples of problems we especially want to hear about:

- reading or changing another workspace's documents, chunks or answers (workspace isolation),
- getting around authentication, or forging or reusing JWTs,
- upload handling that lets a file escape its storage location or run code,
- secrets or personal data exposed in logs, responses or the repository.

Problems that need a misconfigured deployment (for example a weak `JWT_SECRET`, or
`PASSWORD_RESET_RETURN_TOKEN=true` in production) are still worth reporting if the docs or
defaults make that mistake easy to make.
