# Reference Policy: Electricity Customer Portal

**Document ID:** ECP-POL-001\
**Version:** 0.1 (Draft)\
**Status:** Reference only --- for early prototype development\
**Project:** Electricity Customer Portal\
**Business context:** Australian electricity utility provider\
**Last updated:** 29 October 2026

------------------------------------------------------------------------

## 1. Purpose

This document sets out initial policy principles and working constraints
for designing and prototyping the Electricity Customer Portal. It is
intended to guide early requirements, design, implementation, and
testing decisions.

This is a project reference document, not an approved corporate policy
or legal opinion. The electricity provider must review and approve the
relevant policies before any production use.

## 2. Scope

The initial prototype is a web application that allows customers to:

-   View a summary of electricity consumption.
-   View current and previous bills.
-   View basic account details.
-   Explore recent electricity usage trends using sample data.

The prototype should use synthetic or otherwise approved test data. It
is not intended to initiate payments, change supply arrangements,
disconnect or reconnect services, or make binding decisions about
customer accounts.

## 3. Guiding Principles

### 3.1 Privacy by design

-   Collect and display only the information needed for the feature
    being demonstrated.
-   Use synthetic customer, account, billing, and meter data during
    development and demonstrations.
-   Do not place real customer personal information in source control,
    test fixtures, screenshots, logs, or prototype documentation.
-   If real customer information is ever proposed for testing, stop and
    obtain the required privacy, security, and business approvals first.
-   Design the solution with the Australian Privacy Principles (APPs)
    and the Privacy Act 1988 (Cth) in mind where applicable.
    Applicability must be confirmed by the provider.

### 3.2 Security by design

-   Authentication must be required before customer-specific information
    is shown in any connected environment.
-   Authorisation must ensure that a customer can access only their own
    account information.
-   Never hard-code passwords, API keys, tokens, or other secrets in
    source code or configuration committed to source control.
-   Use secure transport for network communication in deployed
    environments.
-   Validate inputs and handle errors without exposing sensitive
    information or internal implementation details.
-   Record security-relevant events appropriately, while avoiding
    unnecessary personal or billing data in logs.

### 3.3 Accuracy and transparency

-   Clearly label prototype data as sample or simulated data.
-   Show usage periods, units, and bill dates where available, and avoid
    implying that simulated values are actual charges or official meter
    readings.
-   Do not present estimates or forecasts as confirmed consumption or
    final bills.
-   If data is missing, stale, or unavailable, communicate that clearly
    rather than silently displaying misleading values.

### 3.4 Accessibility and usability

-   Use clear, plain-language labels and error messages.
-   Support keyboard navigation and visible focus indicators.
-   Provide readable contrast and avoid relying on colour alone to
    convey meaning.
-   Aim to align with WCAG 2.2 Level AA, subject to accessibility review
    and project approval.

### 3.5 Reliability and maintainability

-   Keep the initial design modular so future integrations can be added
    without redesigning the entire application.
-   Separate development, test, and production configuration.
-   Handle unavailable services and invalid responses gracefully.
-   Document material assumptions, known limitations, and changes to
    scope.

## 4. Data Handling Rules

  -----------------------------------------------------------------------
  Data category                       Prototype rule
  ----------------------------------- -----------------------------------
  Customer identity and contact       Use fictional data only.
  details                             

  Account identifiers and service     Use clearly synthetic values; do
  addresses                           not copy real customer records.

  Meter readings and consumption      Use generated sample values and
                                      label them as simulated.

  Bills and charges                   Use sample bills; state that they
                                      are not payable or legally valid.

  Authentication credentials          Use local test accounts or an
                                      approved identity test environment;
                                      never commit secrets.

  Application logs                    Avoid recording passwords, tokens,
                                      full payment details, or
                                      unnecessary personal information.

  Analytics and usage metrics         Use aggregated or synthetic data
                                      for the prototype.
  -----------------------------------------------------------------------

Any future integration with customer, billing, meter, payment, or
identity systems requires a separate data-flow review and approval.

## 5. Access Control

-   Apply least-privilege access to development tools, repositories,
    environments, and any connected services.
-   Use role-based access where required by the implementation.
-   Test that unauthorised users cannot access protected pages or APIs.
-   Do not treat hiding a user-interface element as sufficient access
    control; enforce authorisation on the server side.
-   Administrative access must be restricted to approved personnel in
    any non-local environment.

## 6. Development and Change Management

-   Store source code and configuration templates in version control.
-   Review changes before merging them into the main branch.
-   Run relevant automated tests and code-quality checks before
    promoting a build.
-   Keep environment-specific settings outside application code.
-   Record significant scope changes and their impact on requirements,
    design, testing, and release readiness.
-   Do not deploy to production as part of this prototype without
    explicit business, security, operational, and release approval.

## 7. Minimum Testing Expectations

The prototype should be tested for:

-   Correct display of sample customer, usage, and billing information.
-   Input validation and expected handling of empty, malformed, or
    unavailable data.
-   Authentication and account-level authorisation for protected
    functionality.
-   Appropriate handling of API errors and service timeouts.
-   Responsive behaviour and basic accessibility.
-   Absence of secrets and real customer data in source code, test data,
    and logs.
-   Regression of existing functionality after changes.

Test results and known defects should be recorded. A successful
demonstration alone does not constitute production approval.

## 8. Australian Regulatory and Industry Considerations

The provider must determine which laws, regulations, licences, industry
codes, contractual obligations, and state or territory requirements
apply to its business and customers.

Depending on the provider, jurisdiction, and service model, relevant
considerations may include:

-   The Privacy Act 1988 (Cth) and Australian Privacy Principles, where
    applicable.
-   Applicable energy retail and consumer-protection requirements.
-   Relevant Australian Energy Regulator (AER) requirements and energy
    retail rules, where applicable.
-   Applicable state or territory energy rules and customer hardship or
    support obligations.
-   Accessibility, records management, cybersecurity, and
    incident-response obligations.

This list is indicative, not exhaustive. The prototype must not assume
that one set of requirements applies uniformly across all Australian
electricity providers. Compliance obligations must be validated by the
provider's legal, compliance, privacy, and security teams before
production use.

## 9. Initial Non-Goals

The first prototype does not need to:

-   Connect to live customer, meter, billing, or payment systems.
-   Process payments or issue legally valid bills.
-   Change customer plans, account ownership, or supply arrangements.
-   Initiate disconnection or reconnection.
-   Provide binding tariff calculations or regulated advice.
-   Make automated decisions affecting customer rights or service.
-   Claim compliance certification or production readiness.

These capabilities require explicit scope decisions, additional
controls, and appropriate approvals.

## 10. Open Questions for Later Phases

The following items should be resolved before the project moves toward
production:

1.  Which retailer or utility operating model and Australian
    jurisdiction are in scope?
2.  Which privacy, energy, records-retention, and cybersecurity
    obligations apply?
3.  What identity provider and customer authentication method will be
    used?
4.  Which system is the authoritative source for account, billing, and
    meter data?
5.  What availability, performance, recovery, and support targets are
    required?
6.  Who approves security testing, accessibility testing, user
    acceptance, and production release?
7.  What customer support and complaint-handling pathways must the
    portal expose?

## 11. Review and Approval

This document is a baseline for prototype work only.

Before production implementation, the project owner should arrange
review by the appropriate business owner, architecture, security,
privacy, legal/compliance, accessibility, and operations stakeholders.
Approved policies, standards, and requirements take precedence over this
reference document.

**Approval status:** Not approved for production use.
