# Practical Event Sourcing !

---

# Disclaimer

- My own personal take
- Played with it on personal projects only

---

# What is event sourcing ?

Instead of saving the **current state** of your data, you save the **sequence of events** that led to it.

> The state becomes a projection (aka a view, a read model) — derived by replaying events.

---

# Why use event sourcing ?

<!--
Full audit trails: Every change is recorded, you always know what happened, when, and in what order
Mistakes are recoverable: You can compensate or replay, instead of losing data forever
No information loss: State-based storage only keeps the latest snapshot; events keep the full history
Temporal queries: Reconstruct the state at any point in time by replaying up to a given event
Multiple projections: The same event log can feed different read models (e.g. a balance, a status, a timeline) without re-migrating data
Debugging is easier: Reproduce any bug by replaying the exact sequence of events that caused it
-->

- Full audit trails
- Mistakes are recoverable
- No information loss
- Temporal queries
- Multiple projections
- Debugging is easier

---

# Why not ?

<!--
- CRUD with no history requirements
Event sourcing adds significant complexity — aggregates, events, projections, reconstitution.
For simple CRUD with no audit requirements, it's overkill.

- GDPR / right to erasure

This is the hardest blocker. ES is append-only and immutable by design.
If users can legally request deletion of their personal data, you have a fundamental conflict.
Not impossible, but a real architectural constraint we must plan for upfront.

- High-frequency, low-value writes

Sensor data, metrics, telemetry. If we're storing trucks readings every second from thousands of trucks, we want a time-series database.
The "history" *is* the data — ES adds zero value and creates a massive, slow-to-replay event log.

- Short-lived aggregates with no audit value

A shopping cart that converts to an order. Once converted, nobody cares about every item add/remove during checkout.
The history has no business value — we're paying the complexity cost for nothing.
-->

Some scenarios where ES is surely the **wrong** tool.

- CRUD with no history requirements
- GDPR / right to erasure
- High frequency / low-value writes
- Short lived aggregates with no audit value

---

# What are the costs ?

<!--
- Steep learning curve
The whole team needs to understand the model.
A dev unfamiliar with event sourcing will likely make mistakes that are hard to debug.

- Querying is harder

We can't just `SELECT * WHERE status = 'active'`. Queries require **projections** to be built and maintained separately.

- Schema evolution is painful

Events are immutable and permanent. If our event structure changes (renamed field, new required data), we need migration strategies :
— upcasters (non trivial)
- versioned events (fairly easy for added data)

that are non-trivial to get right…

- Renaming / removing a field requires upcasters
- Splitting or merging events is non trivial
- Event logs that grows forever, at some point we need to snapshot it and loose all ES benefits

-->

- Steep learning curve
- Querying is harder
- Schema evolution is painful (snapshot, upcasters, event versioning, etc.)

---

# IMPORTANT note

Event sourcing events are an internal implementation detail of the aggregate (how state is persisted).
**Not to be confused with domain events** that are what you publish outward so other bounded contexts can react.

> They may look similar but serve completely different purposes.

---

# DEMO TIME !

![](https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExaGRvdXUwdHZmZ3d1MTNyMHE5NzYxaDc1NWt5eTduMmkydTVtODA4NiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/l4FATJpd4LWgeruTK/giphy.gif)
