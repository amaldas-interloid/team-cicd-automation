# Reusable Workflow Contract

## 1. Purpose

This document defines the interface between application repositories and the central Team CI/CD Automation Platform.

It establishes the configurable inputs, mandatory validations, security requirements and expected outputs of reusable GitHub Actions workflows.

The contract allows multiple teams to consume centralized workflows without forcing them to use identical project structures or development tools.

## 2. Design Principles

- Reuse workflows instead of duplicating pipeline implementations.
- Support different application frameworks and project structures.
- Keep mandatory security controls centrally managed.
- Allow project-specific configuration through explicit inputs.
- Use secure defaults wherever possible.
- Avoid exposing secrets to workflows that do not require them.
- Maintain backward compatibility when releasing workflow versions.
- Separate CI, infrastructure deployment and application deployment.

## 3. Common Workflow Inputs

All language-specific CI workflows should follow a consistent input convention wherever applicable.

| Input | Purpose | Required |
|---|---|---|
| working-directory | Application project directory | No |
| runtime-version | Language runtime version | Yes, with documented default if applicable |
| package-manager | Dependency management tool | Yes |
| install-command | Project dependency installation command | Optional override |
| lint-command | Linting command | Optional override |
| test-command | Test execution command | Optional override |
| build-command | Application build command | Optional override |
| artifact-path | Generated artifact location | Required when publishing |
| upload-artifact | Enable artifact publishing | No |

The implementation must define actual input types, defaults and validation rules.

Custom commands must be treated as executable code and reviewed accordingly.

## 4. Python CI Contract

Supported project types include:

- FastAPI
- Django
- Flask
- Other Python applications

Proposed configurable inputs:

| Input | Example |
|---|---|
| runtime-version | 3.12 |
| package-manager | uv, poetry, pip |
| working-directory | backend/ |
| lint-command | ruff check . |
| test-command | pytest |
| build-command | Project-specific |

Mandatory validations:

- Dependency installation.
- Linting.
- Unit tests.
- Dependency vulnerability scanning.

## 5. React CI Contract

Supported project types include React applications using common build tools.

Proposed configurable inputs:

| Input | Example |
|---|---|
| node-version | 24 |
| package-manager | npm, pnpm, yarn |
| working-directory | frontend/ |
| lint-command | npm run lint |
| test-command | npm test |
| build-command | npm run build |
| artifact-path | dist/ or build/ |

Mandatory validations:

- Dependency installation.
- Linting.
- Tests where configured.
- Production build.
- Dependency vulnerability scanning.

## 6. Next.js CI Contract

Supported project types include Next.js applications.

Proposed configurable inputs:

| Input | Example |
|---|---|
| node-version | 24 |
| package-manager | npm, pnpm, yarn |
| working-directory | . |
| lint-command | npm run lint |
| test-command | npm test |
| build-command | npm run build |
| artifact-path | Project-specific |

Mandatory validations:

- Dependency installation.
- Linting.
- Tests where configured.
- Next.js production build.
- Dependency vulnerability scanning.

The workflow must not assume every Next.js application uses static export. SSR and static applications can require different deployment artifacts.

## 7. Ruby CI Contract

Supported project types include:

- Rails
- Sinatra
- Other Ruby applications

Proposed configurable inputs:

| Input | Example |
|---|---|
| ruby-version | 3.4 |
| package-manager | Bundler |
| working-directory | . |
| lint-command | bundle exec rubocop |
| test-command | bundle exec rspec |
| build-command | Project-specific |

Mandatory validations:

- Dependency installation.
- Linting.
- Tests where configured.
- Application build or packaging where applicable.
- Dependency vulnerability scanning.

## 8. Mandatory and Optional Controls

### Mandatory controls

The following controls cannot be disabled by individual application teams:

- Least-privilege GitHub token permissions.
- Secure dependency installation.
- No permanent AWS credentials in CI.
- No accidental secret exposure.
- Required security validation.
- Workflow version control.
- Failure of mandatory checks must block successful CI completion.

### Configurable controls

Teams may configure:

- Runtime versions.
- Package managers.
- Project directories.
- Lint and test commands.
- Build commands.
- Artifact paths.
- Optional additional validation steps.

Configuration must not weaken centrally enforced security requirements.

## 9. Workflow Outputs

Where applicable, reusable CI workflows should expose:

- CI result.
- Build result.
- Artifact identifier.
- Artifact name.
- Artifact location or reference.
- Relevant validation metadata.

Outputs must be documented before consumers depend on them.

## 10. Artifact Contract

Artifacts must:

- Be generated only after required validation succeeds.
- Have a predictable name and identity.
- Be traceable to the source commit.
- Be stored using an approved artifact storage mechanism.
- Be available to authorized deployment workflows.
- Be promoted across environments without rebuilding.

The artifact storage mechanism will be finalized during implementation.

## 11. Secrets and Permissions

- CI workflows should not receive deployment credentials.
- GitHub token permissions must be explicitly restricted.
- Secrets must not be passed unless genuinely required.
- Untrusted pull request code must not receive privileged credentials.
- AWS deployment credentials must be obtained through OIDC in separate deployment workflows.

## 12. Versioning and Compatibility

Reusable workflows will be released using version references.

Example:

```yaml
uses: OWNER/team-cicd-automation/.github/workflows/python-ci.yml@v1
```

Breaking changes require a new major version.

Backward-compatible improvements may be released within the existing major version.

Production consumers should use reviewed immutable commit SHA references where required by organizational supply-chain policy.

## 13. Implementation Status

This document defines the proposed workflow contract.

Exact input names, types, defaults, outputs and validation behavior will be finalized and tested during reusable workflow implementation.
