# Architecture

The AI DLP Proxy is designed as a high-performance, asynchronous gateway that sits between your users (or applications) and external LLM providers.

## System Architecture

![AI DLP Proxy system architecture](/assets/aidlp-architecture.svg)

## Pristine Dual-Pass Pipeline

![AI DLP Proxy pristine dual-pass redaction pipeline](/assets/aidlp-redaction-pipeline.svg)

## Sequence Diagram

The following diagram illustrates the request flow, highlighting the `asyncio.Queue` workers and pristine dual-pass extraction logic.

```mermaid
sequenceDiagram
    participant User
    participant Proxy as AI DLP Proxy
    participant Queue as Asyncio Queue
    participant MLWorker as ML Worker
    participant LLM as Upstream LLM

    User->>Proxy: POST /v1/chat/completions (Sensitive Data)
    Proxy->>Proxy: Content-Type Check (JSON/Text)

    Proxy->>Proxy: Check Static Rules (FlashText)
    Proxy->>Queue: Put (Text, Future)
    Queue->>MLWorker: Process NLP inference
    MLWorker-->>Proxy: Set Future Result

    Proxy->>Proxy: Merge and Deduplicate Offsets (O(N log N))
    Proxy->>Proxy: Apply [REDACTED] tokens

    par Async Operations
        Proxy->>Proxy: Emit Prometheus Metrics
        Proxy->>LLM: Forward Redacted Request
    end

    LLM-->>Proxy: Response
    Proxy->>User: Response
```

## Core Components

### 1. Proxy Core (`mitmproxy`)
The foundation is `mitmproxy`, a robust HTTPS proxy. It handles TLS 1.2+ interception, constant-time `Proxy-Authorization` enforcement (stripping the credential before forwarding), host-scoped local `/_health` probes, and deny-list filtering of binary media types.

### 2. DLP Engine & Queue
The engine uses an asynchronous bounded queue (`maxsize=1000`) and a fixed number of persistent background workers (default 4).
This bounded worker pool architecture protects the proxy from thread-thrashing and memory exhaustion under high concurrency.
- **Static Analysis**: `FlashText` extracts spans instantly.
- **ML Analysis**: `Microsoft Presidio` via SpaCy (`en_core_web_sm`) is executed by the background workers without blocking the main event loop.

### 3. Smart JSON Payload Processing
Before extraction, the proxy parses the `Content-Type` header. If the payload is `application/json`, it is fully deserialized. The proxy then performs a **recursive asynchronous traversal** of the JSON tree.
It applies NLP extraction *only* to string values, preserving keys, integers, and the structural integrity of the JSON. This ensures that a blacklisted term won't accidentally censor a JSON key like `"model"`, which would return a 400 Bad Request from the LLM API.

### 4. Independent Extraction & Offset Merging
Both passes read the **pristine original string**: static extraction never
rewrites the text before the NLP model sees it, so the contextual window SpaCy
depends on stays intact. That, not concurrency, is what preserves accuracy.

The two passes run **sequentially within a request** — `redact()` completes the
FlashText scan, then awaits the ML result — so a single request's redaction
latency is *additive* (static + ML), not the maximum of the two. Static
extraction is microseconds against an ML analysis measured in milliseconds, so
in practice the ML pass dominates. Concurrency across *different* requests is
what the worker pool provides.

Offsets (e.g. `[(5, 12, "PASSWORD"), (8, 15, "PERSON")]`) are collected from
both passes, merged, deduplicated, and substituted in one left-to-right pass
that copies the gaps between spans and joins once.

### 5. Atomic Secret Reloading
The engine spawns a background `_vault_poller` task that connects to HashiCorp Vault. Every 60 seconds, it fetches the latest secrets and creates a new `KeywordProcessor` in memory. Once ready, it performs an **atomic reference swap**, ensuring zero-downtime key rotation without locking the request pipeline.

### 6. Fail Closed Security
If any component of the proxy crashes, the exception is caught, and the proxy returns a well-formed JSON 500 error (`{"error": {"message": "DLP Policy Violation"}}`), explicitly avoiding opaque upstream parser failures.

## Inspection Boundary (Outbound Only)

`aidlp` is designed strictly as an **egress (outbound) DLP control**: it inspects outbound request bodies and query strings before they reach external LLM endpoints.

`DLPAddon.response()` is intentionally a no-op, so **LLM responses are never inspected**. Keeping inspection outbound-only preserves streaming SSE/chunked responses without buffering entire completions in memory and focuses enforcement on preventing internal secrets from leaving your network. Operators should not assume bidirectional redaction: PII or sensitive strings generated or echoed by an upstream model pass through untouched.
