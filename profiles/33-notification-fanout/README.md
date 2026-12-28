# 33 — Notification fan-out

One event triggers notifications across multiple channels (email, SMS, push, Slack). Each channel is an independent observer. Add or remove channels without changing the publisher.

## What this proves

Observer-based fan-out. One function call reaches N subscribers. Each subscriber is independent — add/remove channels by registering/unregistering observers.

## Workers

- `state` (package://) — delivery log
- `fanout` (custom, path://) — publisher + channel subscribers

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 33
iii compose --up

# Send a notification to all channels:
iii call fanout::notify --json '{"event":"order.shipped","user":"alice","message":"Your order is on the way!"}'

# Check delivery log:
iii call state::list --json '{"scope":"notifications"}'
```

## Switch

```sh
./switch 33
iii compose --up
```
