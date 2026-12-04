# GitHub Organization Migration Guide

## 1. Purpose

This document describes the process for transferring the Team CI/CD Automation Platform from a personal GitHub account to a company GitHub organization.

The migration must preserve repository history, workflow functionality and security controls.

## 2. Current and Target Ownership

### Initial ownership

The repository is maintained under a personal GitHub account.

### Target ownership

The repository will eventually be transferred to the approved company GitHub organization.

The repository name and internal architecture should remain consistent wherever possible.

## 3. Pre-Migration Checklist

Before transferring ownership:

- Obtain company approval.
- Confirm the destination GitHub organization.
- Confirm repository naming requirements.
- Review repository collaborators and permissions.
- Review branch protection and repository rulesets.
- Record configured secrets and variables.
- Record GitHub environments and approval requirements.
- Review GitHub Actions permissions.
- Review external integrations and webhooks.
- Review AWS OIDC trust relationships.

## 4. Repository Transfer

Transfer the repository using GitHub's supported repository transfer process.

After transfer:

- Verify repository ownership.
- Verify Git history.
- Verify branches and tags.
- Verify pull requests and issues.
- Verify repository visibility.
- Verify team permissions.

## 5. GitHub Actions Configuration

Review the following after migration:

- Repository secrets.
- Repository variables.
- Environment secrets.
- Environment variables.
- GitHub environment protection rules.
- Required reviewers.
- Workflow permissions.
- Repository rulesets.
- Third-party GitHub App installations.

Do not assume that all settings and integrations are automatically preserved.

## 6. AWS OIDC Configuration

GitHub OIDC allows workflows to obtain temporary AWS credentials without storing permanent AWS access keys.

The AWS IAM trust policy must identify the repository allowed to assume the deployment role.

The GitHub OIDC subject claim can include the repository owner and repository name.

When ownership changes from a personal account to a company organization, review the trust policy and update the repository identity accordingly.

Example subject patterns:

Personal repository:

```text
repo:PERSONAL_OWNER/team-cicd-automation:environment:development
```

Company repository:

```text
repo:COMPANY_ORG/team-cicd-automation:environment:development
```

These are illustrative patterns. The actual subject claim depends on the workflow context and GitHub OIDC configuration.

Verify the issuer, audience and subject restrictions before enabling AWS deployments.

## 7. Reusable Workflow References

Application repositories consuming the central workflows must use the correct repository owner after migration.

Example:

Before migration:

```yaml
uses: PERSONAL_OWNER/team-cicd-automation/.github/workflows/python-ci.yml@v1
```

After migration:

```yaml
uses: COMPANY_ORG/team-cicd-automation/.github/workflows/python-ci.yml@v1
```

Review all consuming repositories and update their references where required.

Verify that workflow access permissions allow consumers to call the central repository.

## 8. Post-Migration Validation

After migration:

- Validate repository permissions.
- Verify protected branch settings.
- Test reusable workflow access.
- Run CI workflows.
- Verify environment approval controls.
- Verify OIDC authentication.
- Validate AWS role permissions.
- Test development deployment.
- Review audit logs.

Production deployment must remain disabled until the migration checks are successful.

## 9. Rollback and Recovery

Before migration, record the existing repository configuration.

If critical functionality breaks:

- Pause deployment workflows.
- Investigate permission and configuration changes.
- Restore the required repository and organization settings.
- Revalidate workflow access and AWS authentication.
- Resume deployments only after successful validation.

Repository ownership changes and integrations must be reviewed carefully before resuming production operations.

## 10. Migration Completion Criteria

Migration is complete when:

- The repository is owned by the company organization.
- Required permissions and governance settings are active.
- Reusable workflows are accessible to approved teams.
- AWS OIDC trust is correctly configured.
- CI workflows pass.
- Deployment approvals work.
- Documentation reflects the new ownership.
