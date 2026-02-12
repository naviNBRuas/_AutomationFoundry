# Support

## Getting Help

Thank you for using Automation-Foundry! If you need help or have questions, here are your options:

### 📚 Documentation

Before asking for help, please check our documentation:

- **[README.md](./README.md)**: Overview, quick start, and module descriptions
- **[ARCHITECTURE.md](./ARCHITECTURE.md)**: Detailed design patterns and integration examples
- **[CONTRIBUTING.md](./CONTRIBUTING.md)**: Development setup and contribution guidelines
- **Module-specific READMEs**: Each module has its own README with API documentation

### 💬 Community Support

For general questions, discussions, and community support:

- **GitHub Discussions**: [Start a discussion](https://github.com/YOUR_ORG/automation-foundry/discussions)
  - Ask questions
  - Share your use cases
  - Discuss feature ideas
  - Connect with other users

### 🐛 Bug Reports

If you've found a bug:

1. **Search existing issues**: Check if someone has already reported it
2. **Create a new issue**: Use our [bug report template](https://github.com/YOUR_ORG/automation-foundry/issues/new?template=bug_report.md)
3. **Include details**: 
   - Module and version
   - Python version
   - Minimal reproduction steps
   - Expected vs actual behavior
   - Relevant logs or error messages

### 💡 Feature Requests

To suggest new features or enhancements:

1. **Check the roadmap**: See if it's already planned in [README.md](./README.md#-roadmap)
2. **Open a discussion**: Share your idea in GitHub Discussions first
3. **Create a feature request**: Use our [feature request template](https://github.com/YOUR_ORG/automation-foundry/issues/new?template=feature_request.md)

### 🔒 Security Vulnerabilities

**DO NOT** open public issues for security vulnerabilities.

Please refer to our [Security Policy](./SECURITY.md) for instructions on privately reporting security issues.

### 📧 Direct Contact

For sensitive matters not suitable for public discussion:

- **Maintainers**: See [CODEOWNERS](./CODEOWNERS) for maintainer contacts
- **Security**: Follow the process in [SECURITY.md](./SECURITY.md)

## Commercial Support

### Enterprise Support

For organizations requiring:
- Dedicated support channels
- SLA guarantees
- Custom feature development
- Training and consulting
- Priority bug fixes

Please contact: [INSERT COMMERCIAL SUPPORT EMAIL]

### Professional Services

We offer:
- **Architecture consulting**: Design review and best practices
- **Implementation assistance**: Help integrating modules into your systems
- **Custom development**: Tailored features for your use case
- **Training workshops**: Team training on Automation-Foundry

Contact: [INSERT PROFESSIONAL SERVICES EMAIL]

## Response Times

### Community Support (Free)

- **GitHub Issues**: Typically reviewed within 3-5 business days
- **GitHub Discussions**: Community-driven, response time varies
- **Pull Requests**: Reviewed within 5-7 business days

### Enterprise Support (Paid)

- **Critical issues**: 4-hour response SLA
- **High priority**: 24-hour response SLA
- **Normal priority**: 2-business-day response SLA
- **Dedicated Slack channel**: Real-time support

## Helpful Tips

To get the fastest help:

1. **Be specific**: Include version numbers, error messages, and steps to reproduce
2. **Show your work**: Share relevant code snippets or configurations
3. **Check compatibility**: Ensure you're using supported Python versions (3.11+)
4. **Search first**: Many questions have already been answered
5. **Be respectful**: Follow our [Code of Conduct](./CODE_OF_CONDUCT.md)

## Self-Service Resources

### Example Code

- **Module examples**: Check the `examples/` directory in each module
- **Integration patterns**: See [ARCHITECTURE.md](./ARCHITECTURE.md#integration-patterns)
- **Test suites**: Review `tests/` directories for usage examples

### Troubleshooting Guides

Common issues and solutions:

#### Import Errors

```bash
# Ensure module is installed
cd <module-name>
pip install -e .

# Check Python version
python --version  # Should be 3.11+
```

#### Test Failures

```bash
# Install dev dependencies
pip install pytest pytest-cov mypy ruff

# Run tests
pytest tests/ -v
```

#### Type Checking Issues

```bash
# Run mypy
mypy src/ --strict
```

## Contributing

If you'd like to contribute to Automation-Foundry:

- Read our [Contributing Guide](./CONTRIBUTING.md)
- Check open issues labeled `good first issue` or `help wanted`
- Join discussions to help other users

## Stay Updated

- **Star the repository** to get notifications of releases
- **Watch releases** for version updates
- **Follow discussions** for announcements

---

Thank you for being part of the Automation-Foundry community! 🎉
