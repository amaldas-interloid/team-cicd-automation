# Team CI/CD Automation Platform

A centralized and reusable CI/CD automation platform designed to standardize application validation, infrastructure provisioning and deployment across development teams.

## 1. Overview

This repository provides reusable GitHub Actions workflows, infrastructure automation and CI/CD governance policies.

Application teams can integrate these workflows into their own repositories without having to independently implement and maintain their entire CI/CD pipeline.

## 2. Supported Technologies

| Technology | Purpose |
|---|---|
| Python | Application CI |
| React | Frontend CI |
| Next.js | Application CI |
| Ruby | Application CI |
| AWS CDK (Python) | Infrastructure as Code |
| Terraform | Planned future IaC alternative |

## 3. Architecture

The platform follows a reusable workflow architecture.

Application repositories consume workflows from this central repository.

The automation platform separates:

- Continuous Integration (CI)
- Infrastructure Deployment
- Application Deployment

Each responsibility is maintained independently.

## 4. Repository Structure

```text
team-cicd-automation/
├── .github/
│   ├── workflows/
│   └── CODEOWNERS
├── cdk/
│   ├── constructs/
│   ├── stacks/
│   └── tests/
├── config/
│   ├── development/
│   ├── staging/
│   └── production/
├── policies/
├── templates/
│   ├── python/
│   ├── react/
│   ├── nextjs/
│   └── ruby/
├── docs/
├── tests/
├── .gitignore
└── README.md
```

## 5. Core Capabilities

### Reusable CI Workflows

- Python application validation.
- React application validation.
- Next.js application validation.
- Ruby application validation.

### Infrastructure Automation

- AWS CDK using Python.
- Reusable infrastructure constructs.
- Environment-specific configuration.
- Infrastructure validation and security checks.
- Custom team-owned CDK support.

### Application Deployment

- Configurable deployment targets.
- Artifact-based deployments.
- Environment-specific deployment workflows.
- Development and production deployment controls.

## 6. Security and Governance

The platform follows production-oriented governance principles:

- Pull request approval requirements.
- Protected branches.
- Required CI checks.
- Least-privilege permissions.
- GitHub OIDC authentication for AWS.
- Secret and dependency scanning.
- Production environment approvals.
- Deployment concurrency controls.
- Deployment auditability and rollback planning.

Detailed requirements are maintained in the `policies/` directory.

## 7. Deployment Strategy

The platform separates infrastructure deployment from application deployment.

Development deployments may run automatically after successful validation.

Production deployments require manual approval.

AWS accounts, regions, deployment targets and environment settings must be configurable.

## 8. Adoption by Application Teams

Teams will consume reusable workflows from their application repositories.

The central workflow interface and required inputs will be documented before the platform is released for team adoption.

## 9. Development Status

The platform is currently under development.

Initial development focuses on repository standards, CI/CD governance, reusable workflows and AWS CDK validation.

Real AWS deployments will be enabled after the required company approvals and AWS access are available.

## 10. Documentation

Additional documentation:

- `docs/architecture.md` – Platform architecture.
- `docs/getting-started.md` – Adoption instructions.
- `docs/migration-guide.md` – Migration from personal GitHub ownership to company organization.
- `policies/` – CI/CD governance requirements.