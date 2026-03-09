# Event sourcing demo

## Goal

- Present what is event sourcing
- Show a practical use case around invoices

# What is event sourcing

CLAUDE: Write a very small brief, be as short as possible. Event sourcing is basically saving events in DB instead of state.
If you think it's enough, just use this.
If you think it needs additional info, write it below.

# Practical example

We want to show an example for some invoices. We are in a Transport Management System, so the invoices are related to transports.
Transports are not event sourced, only the invoice will be, as the example needs to fit a real world scenario where everything is not perfect.

To keep the example brief :

- an invoice can be linked to multiple transports
- a transport holds its invoiced status
- a transport can be linked to multiple invoices (in case an invoice got canceled or refunded)

Let's brainstorm some scenario ideas around this simple model.
