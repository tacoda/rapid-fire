# 06-etl-pipeline — fetch → transform → store

Chain `scrapling` (fetch), `fp` (transform), and `state` (store) into a
data pipeline. No custom code for the plumbing — just compose existing
workers with `fp::pipe`.
