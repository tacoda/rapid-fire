# 04-queue — durable queue + consumer worker

Add the `queue` worker. Publish work to a topic, a consumer processes it
with automatic retries and a dead-letter queue. Fire-and-forget becomes
reliable async processing.
