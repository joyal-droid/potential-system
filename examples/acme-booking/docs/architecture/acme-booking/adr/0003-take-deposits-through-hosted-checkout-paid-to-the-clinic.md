# ADR-0003: Take deposits through hosted checkout, paid to the clinic

- Status: Accepted
- Date: 2026-12-17

## Context

Patients pay a deposit when they book. The deposit belongs to the clinic; Acme takes a small fee per booking. The founder confirmed during intake that Acme should never hold customers' money. Handling card numbers would bring card-industry security obligations, and holding or paying out money would need a ledger, reconciliation of balances and probably a licence, none of which one developer can carry.

## Decision

We will take deposits on the payment provider's hosted checkout page, charged directly to each clinic's own connected account, with Acme's fee collected by the provider as an application fee. Acme stores only the provider's references, the amount and the status.

## Options considered

| Option | For | Against |
|---|---|---|
| Hosted checkout, direct charge to the clinic's account | No card data reaches our systems; the provider pays the clinic and handles disputes; refunds are one call | Each clinic must complete the provider's onboarding; we depend on the provider's availability |
| Collect deposits into Acme's account and pay clinics out | One onboarding, more control over the flow | Acme would hold other people's money: ledger, payout reconciliation, liability for refunds and disputes, regulatory exposure |
| Embedded card form on our own pages | Slightly smoother page | Card data would pass through our pages, widening security scope for no real gain |
| No online payment, deposit by bank transfer | Nothing to integrate | No automation; defeats the purpose of reducing no-shows |

## Consequences

- The system does not need a double-entry ledger. One payment record per deposit, idempotency keys, signature-verified notifications and a reconciliation job are enough.
- Onboarding a clinic includes the provider's identity checks, which can take days; the pilot plan allows for that.
- The late-payment case (payment after the hold expired) must be handled explicitly with an automatic refund.

## Revisit when

The product starts to hold balances, split a payment between parties itself or pay out on its own schedule, or a clinic needs a payment method the provider does not offer.
