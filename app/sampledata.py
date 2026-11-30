"""Bundled sample corpus: SOPs, a contract, and a policy across two tenants.
Kept as module constants so the app ships with its demo data anywhere,
including serverless cold starts."""

DOCS = [
    {
        "id": "acme-refund-sop",
        "tenant": "acme",
        "title": "Refund Processing SOP",
        "kind": "sop",
        "body": """# Refund Processing SOP

## Scope
This SOP covers customer refund requests for Acme retail orders.

## Standard refunds
Refunds under 500 USD are auto-approved when the order is less than 30 days old
and the payment method is still active. The agent verifies the order in the ERP,
then issues the refund to the original payment method within 2 business days.

## Escalated refunds
Refunds of 500 USD or more, or orders older than 30 days, require a support
lead's approval. The lead reviews the order history and must respond within
1 business day. Partial refunds follow the same thresholds.

## Fraud checks
If an account has more than 3 refund requests in 60 days, the request is routed
to the fraud review queue before any approval.
""",
    },
    {
        "id": "acme-sla-contract",
        "tenant": "acme",
        "title": "Acme-Meridian Support SLA",
        "kind": "contract",
        "body": """# Support Services Agreement

## Response times
Priority 1 incidents receive a first response within 1 hour, 24 hours a day,
7 days a week. Priority 2 incidents receive a first response within 4 business
hours. Priority 3 requests receive a first response within 1 business day.

## Resolution targets
Priority 1 incidents have a resolution target of 8 hours. Priority 2 incidents
have a resolution target of 2 business days. These are targets, not guarantees.

## Penalties
If monthly Priority 1 response compliance falls below 99 percent, the customer
may claim a service credit of 5 percent of the monthly fee for that month.
""",
    },
    {
        "id": "globex-expense-policy",
        "tenant": "globex",
        "title": "Globex Expense Policy",
        "kind": "sop",
        "body": """# Globex Expense Policy

## Meals
Employees may expense meals up to 75 USD per day while travelling. Alcohol is
not reimbursable. Itemized receipts are required for any meal over 25 USD.

## Travel
Economy class is the default for flights under 6 hours. Flights over 6 hours
may be booked in premium economy with manager pre-approval.

## Software
Software subscriptions under 100 USD per month need no pre-approval. Anything
higher requires a ticket to IT procurement with a business justification.
""",
    },
]
