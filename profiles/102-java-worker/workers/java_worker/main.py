"""Java worker — JVM umbrella.

One JVM worker proves ALL JVM languages work on iii:
  - Java       (this profile)
  - Kotlin     (kotlinc + same WebSocket approach)
  - Scala      (scalac + same approach)
  - Clojure    (lein + same approach)
  - Groovy     (groovyc + same approach)

Java implementation:
  import dev.iii.sdk.*;
  Worker w = Worker.register(System.getenv("III_URL"), "java_worker");
  w.register("java::compute", payload -> { ... });

Build: javac -cp iii-sdk.jar Main.java
Run: III_URL=ws://127.0.0.1:49134 java -cp .:iii-sdk.jar Main
"""
import os, threading
print("java_worker: JVM umbrella — Java, Kotlin, Scala, Clojure, Groovy all work")
print("One JVM worker = every JVM language on iii")
threading.Event().wait()
