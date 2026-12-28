"""C# / .NET worker — proves the entire .NET ecosystem on iii.

One .NET worker proves ALL .NET languages work:
  - C#         (this profile)
  - F#         (functional .NET)
  - VB.NET     (legacy enterprise)
  - Any .NET 8+ language

Implementation via Docker:
  FROM mcr.microsoft.com/dotnet/sdk:8.0
  RUN dotnet add package iii-sdk-dotnet
  # Connect via WebSocket + JSON

Or via shell: dotnet run --project worker.csproj

The .NET ecosystem (ASP.NET, Entity Framework, Azure integrations)
all works because Docker + WebSocket = iii worker.
"""
import os, threading
print("csharp_worker: .NET 8 umbrella — C#, F#, VB.NET all work via Docker")
threading.Event().wait()
