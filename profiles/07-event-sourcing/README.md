# 07-event-sourcing — append-only event log + projections

Use the `iii-stream` worker as an event store. A custom `bank` worker
appends events (deposit, withdraw) and a `projector` builds read-side
views (account balance) by replaying the stream.
