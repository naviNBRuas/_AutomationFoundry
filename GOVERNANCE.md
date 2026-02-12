# Governance

## Project Governance Model

Automation-Foundry follows a **benevolent dictator governance model** with clear paths to maintainer and committer status for active contributors.

## Roles and Responsibilities

### Project Lead

**Current Lead**: @navinBRuas

Responsibilities:
- Set overall project vision and direction
- Make final decisions on contentious issues
- Approve new maintainers and committers
- Manage releases and versioning strategy
- Represent the project in public forums

### Maintainers

Maintainers have commit access and are responsible for:
- Reviewing and merging pull requests
- Triaging issues
- Maintaining code quality standards
- Releasing module versions
- Mentoring contributors

**Current Maintainers**: See [CODEOWNERS](./CODEOWNERS)

**Becoming a Maintainer**:
1. Consistent high-quality contributions over 6+ months
2. Deep understanding of one or more modules
3. Active participation in reviews and discussions
4. Nomination by existing maintainer
5. Approval by project lead

### Committers

Committers have demonstrated expertise in specific areas and can:
- Review pull requests in their domain
- Participate in technical decisions
- Contribute to architectural discussions

**Becoming a Committer**:
1. Multiple merged pull requests
2. Understanding of project architecture
3. Active for 3+ months
4. Nomination by maintainer

### Contributors

Anyone who contributes code, documentation, or participates in discussions.

All contributors are expected to follow our [Code of Conduct](./CODE_OF_CONDUCT.md).

## Decision Making

### Consensus Building

For most decisions, we strive for rough consensus:

1. **Proposal**: Ideas shared in GitHub Discussions or issues
2. **Discussion**: Community provides feedback (1-2 weeks)
3. **Refinement**: Proposal updated based on feedback
4. **Decision**: Maintainers reach consensus or project lead decides

### Types of Decisions

#### Minor Decisions (No formal process)
- Bug fixes
- Documentation improvements
- Code style changes
- Dependency updates

#### Moderate Decisions (Maintainer consensus)
- New features in existing modules
- API changes (non-breaking)
- New dependencies
- CI/CD changes

#### Major Decisions (Project lead approval required)
- New modules
- Breaking API changes
- Architectural changes
- License changes
- Governance changes

## Module Ownership

Each module has designated owners responsible for:
- Module roadmap and features
- Pull request reviews
- Issue triage
- Documentation
- Releases

Module ownership is documented in [CODEOWNERS](./CODEOWNERS).

## Release Process

### Versioning

We follow [Semantic Versioning](https://semver.org/):
- **Major** (X.0.0): Breaking changes
- **Minor** (0.X.0): New features, backward compatible
- **Patch** (0.0.X): Bug fixes

### Release Cadence

- **Modules**: Independent release cycles as needed
- **Repository**: Coordinated releases quarterly
- **Security patches**: As needed

### Release Checklist

1. All tests passing
2. Documentation updated
3. CHANGELOG.md updated
4. Version bumped in pyproject.toml
5. Git tag created
6. Release notes published

## Communication Channels

### Public Channels

- **GitHub Issues**: Bug reports, feature requests
- **GitHub Discussions**: Questions, ideas, general discussion
- **Pull Requests**: Code review and collaboration

### Maintainer Channels

- **Maintainer sync**: Monthly video call
- **Private channel**: For security and sensitive issues

## Contribution Process

See [CONTRIBUTING.md](./CONTRIBUTING.md) for detailed contribution guidelines.

### Quick Overview

1. **Fork** the repository
2. **Create** a feature branch
3. **Make** changes with tests
4. **Submit** pull request
5. **Address** review feedback
6. **Merge** once approved

## Code Review Standards

### All Pull Requests Must:

- ✅ Pass CI checks (tests, linting, type checking)
- ✅ Include tests for new features
- ✅ Update documentation
- ✅ Follow code style (ruff, mypy)
- ✅ Include clear commit messages
- ✅ Be reviewed by at least one maintainer

### Review Timeline

- **Critical fixes**: 24-48 hours
- **Features**: 3-7 days
- **Documentation**: 2-5 days

## Conflict Resolution

### Technical Disagreements

1. **Discussion**: Share perspectives in issue/PR
2. **Compromise**: Look for middle ground
3. **Escalation**: Module owner decides
4. **Final call**: Project lead decides if needed

### Code of Conduct Violations

Follow the process in [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md):
1. Report to maintainers
2. Investigation
3. Action based on severity
4. Appeal process available

## Licensing

- **Code**: MIT License (see [LICENSE](./LICENSE))
- **Documentation**: CC BY 4.0
- **Contributions**: By submitting, you agree to license under project licenses

## Security

Security issues are handled separately. See [SECURITY.md](./SECURITY.md).

## Changes to Governance

Governance changes require:
1. Discussion period (minimum 2 weeks)
2. Consensus of all maintainers
3. Approval by project lead
4. Update to this document

## Current Status

- **Project Phase**: Active Development (v0.1.x)
- **Stability**: Beta - APIs may change
- **Community**: Growing, contributions welcome

## Acknowledgments

This governance model is inspired by:
- Python Software Foundation
- Apache Software Foundation
- Linux Foundation

---

**Last Updated**: January 5, 2026  
**Version**: 1.0
