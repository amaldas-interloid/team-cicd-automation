# Platform Architecture

## 1. Purpose

The Team CI/CD Automation Platform provides centralized, reusable CI/CD capabilities for multiple application repositories.

Its primary objective is to standardize application validation, infrastructure provisioning, deployment and security governance while allowing individual teams to configure their own requirements.

## 2. Architectural Principles

The platform follows these principles:

- Centralized workflow management.
- Reusable GitHub Actions workflows.
- Separation of CI and CD responsibilities.
- Separation of infrastructure deployment and application deployment.
- Configurable deployment targets.
- Environment-specific configuration.
- Least-privilege access.
- Build once and promote the same artifact.
- Production deployment approval.
- Independent application repositories.

## 3. High-Level Components

### 3.1 Application Repositories

Each development team maintains its application in a separate GitHub repository.

Supported application types:

- Python
- React
- Next.js
- Ruby

Application repositories are responsible for application source code and project-specific configuration.

They consume reusable workflows from the central automation repository.

### 3.2 Central Automation Repository

The central repository provides:

- Language-specific CI workflows.
- Infrastructure deployment workflows.
- Application deployment workflows.
- AWS CDK infrastructure implementation.
- Reusable infrastructure constructs.
- Governance and security policies.
- Configuration contracts and documentation.

### 3.3 AWS Infrastructure

AWS is the initial infrastructure provider.

AWS CDK with Python is the first supported Infrastructure as Code framework.

Terraform may be introduced as an alternative in a future phase.

AWS account IDs, regions, deployment roles and environment-specific settings must be configurable.

## 4. CI Architecture

Each supported application type has an independent reusable CI workflow.

The CI process includes:

1. Source checkout.
2. Runtime and dependency setup.
3. Code formatting and linting.
4. Unit testing.
5. Build validation.
6. Security scanning.
7. Artifact generation.
8. Artifact publishing.

Each language-specific workflow can be maintained independently.

## 5. CD Architecture

Continuous Deployment is separated into two responsibilities.

### 5.1 Infrastructure Deployment

Responsible for provisioning and updating cloud infrastructure.

Initial implementation:

- AWS CDK with Python.
- Infrastructure synthesis.
- Infrastructure tests.
- Security validation.
- Deployment using GitHub OIDC.
- Environment-specific configuration.

Teams may use common infrastructure constructs or provide their own custom CDK application.

### 5.2 Application Deployment

Responsible for deploying validated application artifacts.

The deployment workflow must support configurable deployment targets.

Application deployment must not be coupled to infrastructure deployment.

## 6. Environment Strategy

The platform defines three logical environments:

- Development
- Staging
- Production

Environment-specific settings must be supplied through configuration and protected GitHub environments.

Development deployments may run automatically after successful validation.

Production deployments require manual approval.

Actual AWS account mappings will be configured after company approval.

## 7. Security Architecture

The platform enforces the following security principles:

- GitHub OIDC for AWS authentication.
- No permanent AWS access keys.
- Least-privilege workflow permissions.
- Restricted AWS IAM roles.
- Protected production environments.
- Required pull request approvals.
- Dependency and secret scanning.
- Version-controlled workflow references.
- Deployment concurrency controls.

## 8. Artifact Management

Application artifacts must be generated and validated before deployment.

The same validated artifact must be promoted across environments.

The platform must record artifact identity and deployment outcomes to support traceability and rollback.

The artifact storage provider will be configurable based on the selected deployment target.

## 9. Repository Ownership

Initial development will take place under a personal GitHub account.

After company approval, the repository will be transferred to the company GitHub organization.

The migration must include a review of:

- Repository permissions.
- Secrets and variables.
- GitHub environments and approvals.
- Repository rulesets.
- AWS OIDC trust policies.
- Workflow references.
- Organization-level policies.

## 10. Architectural Evolution

Initial release:

- Four reusable CI workflows.
- Separate infrastructure and application deployment workflows.
- AWS CDK with Python.
- Configurable deployment settings.

Future enhancements:

- Terraform as an alternative IaC framework.
- Additional deployment providers.
- Additional language support.
- Centralized workflow version management.
- Extended compliance and policy validation.
