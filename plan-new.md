# Event sourcing demo

## Goal

- Present what is event sourcing
- Show a practical use case around invoices

# What is event sourcing

Instead of saving the current state of your data, you save the sequence of events that led to it. The state becomes a projection — derived by replaying events.

# Practical example

We want to show an example for some invoices. We are in a Transport Management System, so the invoices are related to transports.
Transports are not event sourced, only the invoice will be, as the example needs to fit a real world scenario where everything is not perfect.

To keep the example brief :

- an invoice can be linked to multiple transports
- a transport holds its invoiced status
- a transport can be linked to multiple invoices (in case an invoice got canceled or refunded)

Let's brainstorm some scenario ideas around this simple model.

## Demo scenario: The bug and the fix

An invoice starts in **Draft** state. Transports can be added freely. Once **Finalized**, it should be immutable.

**The demo flow:**

1. Create an invoice (Draft), add Transport A and B, finalize it → state looks correct
2. **The bug**: intentionally omit the finalization check — add Transport C to the finalized invoice, it goes through
3. Show the problem with **state-based storage**: 3 transports linked, no way to tell which was added by mistake without external logs/guessing
4. Show the power of **event sourcing**: the event log clearly shows `TransportAdded(C)` happened *after* `InvoiceFinalized` — the mistake is obvious
5. **Fix option 1**: remove the bad event from the log (simple, loses audit trail)
6. **Fix option 2**: append a compensating `TransportRemoved(C)` event — mistake and correction both preserved

**Then fix the bug**: add the guard (`raise` if invoice is finalized), show it now rejects the invalid action.

**Key message**: event sourcing doesn't prevent bugs, but it makes mistakes visible and correctable without data loss.
