# 15-workflow-engine — multi-step business processes with compensation

A saga-style workflow engine built from `queue` + `state`. Multi-step
processes with automatic compensation (rollback) when a step fails.
Order processing: reserve → charge → ship, with undo on failure.
