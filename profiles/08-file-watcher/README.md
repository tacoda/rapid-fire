# 08-file-watcher — custom trigger type

Register a custom `fs::watch` trigger type. When a file changes, the
engine fires bound functions. No polling — the worker pushes events onto
the bus. This is the deepest leverage in iii: turning any native event
source into a first-class trigger.
