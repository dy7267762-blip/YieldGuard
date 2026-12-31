# Investigation and agent sequences

```mermaid
sequenceDiagram
  actor E as Engineer
  participant UI as React
  participant API as FastAPI
  participant DB as PostgreSQL
  actor M as Quality manager
  E->>UI: Select ranked sensor
  UI->>API: POST /investigations
  API->>DB: Save snapshot and opening audit entry
  E->>API: Generate and edit report
  E->>API: Submit
  API->>DB: Lock and set Pending
  M->>API: Approve or reject
  API->>DB: Check role and state, commit decision and audit
  DB-->>UI: Closed or Rejected on refresh
```

```mermaid
sequenceDiagram
  participant API as Draft endpoint
  participant Agent as Bounded tool loop
  participant LLM as Ollama
  participant DB as PostgreSQL
  API->>Agent: Investigation and snapshot
  loop Select unused evidence tools
    Agent->>LLM: Request and allowed tool names
    LLM-->>Agent: Selected name
    Agent->>DB: Read evidence or retrieve FMEA
    DB-->>Agent: Results
  end
  Agent->>LLM: Ask a verification question
  Agent->>DB: Save eight sections and sources
  Agent-->>API: Recommendation and trace
  API->>DB: Persist run and audit
```
