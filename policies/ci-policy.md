
# Continuous Integration Policy

Every pull request must pass the relevant language-specific CI workflow.

## Required validation

- Dependency installation.
- Code formatting and linting.
- Unit tests.
- Build validation.
- Dependency vulnerability scanning.
- Secret scanning.

## Quality requirements

- Failed required checks block merging.
- Build artifacts must be generated only after validation.
- Workflow permissions must follow least privilege.
- Dependencies and GitHub Actions should be version-pinned.
- CI workflows must not expose secrets in logs.

## Supported project types

- Python
- React
- Next.js
- Ruby
