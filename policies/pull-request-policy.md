
# Pull Request Governance Policy

## 1. Branch Strategy

- main: Protected production-ready branch.
- develop: Integration branch.
- feature/*: New features.
- fix/*: Bug fixes.
- hotfix/*: Urgent production fixes.

## 2. Pull Request Requirements

Every change must be submitted through a pull request.

- At least one approval is required.
- Authors cannot approve their own pull requests.
- Required CI checks must pass.
- All review conversations must be resolved.
- Direct pushes to main are prohibited.
- New commits after approval require re-review.

## 3. Merge Strategy

- Only authorized contributors can merge.
- Squash merging is preferred.
- Force pushes to protected branches are prohibited.

## 4. Code Ownership

- Critical files must have designated code owners.
- Code owner approval is required for protected areas.
