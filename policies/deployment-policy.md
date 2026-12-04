
# Deployment Governance Policy

## Infrastructure Deployment

- AWS CDK with Python is the initial supported IaC framework.
- Infrastructure changes must pass synthesis and security validation.
- Deployment must use GitHub OIDC authentication.
- AWS account and region must be configurable.
- Infrastructure deployment requires an approved environment.

## Application Deployment

- Application deployment must be separate from infrastructure deployment.
- Build artifacts must be generated and validated before deployment.
- The same artifact must be promoted across environments.
- Development deployment may be automated after successful checks.
- Production deployment requires manual approval.

## Deployment Safety

- Prevent conflicting deployments.
- Record deployment outcomes.
- Provide a rollback strategy.
