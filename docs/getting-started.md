# Getting Started

## 1. Introduction

This guide explains how application teams can integrate their repositories with the Team CI/CD Automation Platform.

The platform provides reusable GitHub Actions workflows so teams do not need to independently implement their CI/CD pipelines.

## 2. Prerequisites

Before integration, teams need:

- A GitHub application repository.
- Access to the central automation repository.
- GitHub Actions enabled.
- Appropriate repository permissions.
- Project-specific build and test commands.
- Deployment configuration when deployment is required.

## 3. Supported Application Types

The initial release supports:

- Python
- React
- Next.js
- Ruby

Each application type will have an independent reusable CI workflow.

## 4. How Reusable Workflows Work

A reusable workflow is defined in the central repository.

An application repository calls it using the GitHub Actions `uses` syntax.

Example:

```yaml
name: Application CI

on:
  pull_request:
    branches:
      - main

permissions:
  contents: read

jobs:
  ci:
    uses: YOUR_GITHUB_OWNER/team-cicd-automation/.github/workflows/nextjs-ci.yml@v1
```

The example assumes that the central workflow is published under the specified path and version.

The actual workflow path and required inputs will be documented when the reusable workflow implementation is completed.

## 5. Workflow Versioning

Teams should consume stable, reviewed workflow versions.

Example:

```yaml
uses: YOUR_GITHUB_OWNER/team-cicd-automation/.github/workflows/nextjs-ci.yml@v1
```

For stricter supply-chain security, organizations may pin workflows to a reviewed full commit SHA.

Workflow updates must be tested before being released to consumers.

## 6. CI Integration

The central platform will provide independent CI workflows for:

- Python
- React
- Next.js
- Ruby

Each workflow will support configurable project requirements such as:

- Runtime version.
- Dependency manager.
- Project directory.
- Lint command.
- Test command.
- Build command.
- Artifact output path.

Exact inputs and defaults will be defined in the workflow interface documentation.

## 7. Deployment Integration

Application deployment and infrastructure deployment are independent workflows.

Teams must configure their deployment target and environment requirements.

Infrastructure deployment initially uses AWS CDK with Python.

Application deployment supports configurable deployment targets.

## 8. AWS Authentication

AWS deployment workflows will use GitHub OpenID Connect.

Teams must configure:

- An AWS IAM role.
- An OIDC trust relationship.
- Required AWS permissions.
- GitHub environment configuration.

Permanent AWS access keys must not be stored in repository secrets.

AWS deployment integration will be enabled after company approval.

## 9. Environment Strategy

The platform supports:

- Development
- Staging
- Production

Development deployment may be automated after successful checks.

Production deployment requires manual approval through protected GitHub environments.

## 10. Support and Contribution

Teams should follow the centralized governance policies.

Requests for additional language support, deployment targets or workflow capabilities should be submitted through the approved contribution process.

## 11. Current Availability

The platform is under development.

Workflow paths, inputs and supported deployment targets will be finalized and documented as each capability is implemented.
