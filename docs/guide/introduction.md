# What is AI DLP Proxy?

AI DLP Proxy (`aidlp`) is an HTTP/HTTPS Data Loss Prevention gateway designed to sit between your applications, agents, or developer workstations and external LLM providers (such as OpenAI, Anthropic, or internal inference endpoints).

## Why use it?

Developers and automated workflows frequently send API keys, customer PII, or internal identifiers inside LLM prompts. `aidlp` intercepts outbound requests and redacts sensitive data *before* it leaves your network, while keeping JSON payloads valid and failing closed if inspection fails.

## Key Capabilities

- **Pristine Dual-Pass Redaction**: Runs FlashText static rules and Microsoft Presidio / SpaCy NLP on the unmodified original string, merges overlapping spans in `O(N log N)`, and substitutes `[REDACTED]` in one pass.
- **JSON AST-Safe Traversal**: Redacts string values inside `application/json` bodies without mutating keys or schema types, and inspects query strings alongside request bodies.
- **HTTPS Inspection (TLS 1.2+)**: Built on `mitmproxy` with TLS 1.2+ minimums and upstream server certificate verification enabled by default.
- **Authenticated & Loopback-First**: Defaults to `127.0.0.1` for both proxy and metrics listeners; refuses to bind routable interfaces without `proxy.auth_token`.
- **Vault & File Atomic Hot-Reload**: Background 60-second poller refreshes redaction terms via atomic reference swap, with a circuit breaker for HashiCorp Vault and durable `terms.txt.bak` writes for local files.
- **Enterprise Observability**: Exposes Prometheus metrics on `127.0.0.1:9090`, structured JSON logs with `X-Request-ID`, and a real-state JSON `/_health` probe.

## Inspection Boundary

`aidlp` inspects **outbound requests only** (request bodies and query strings sent to upstream LLM providers). Responses returned by the LLM are forwarded untouched so streaming completions stay unbuffered; `aidlp` is an egress data-loss control, not a response content filter. The URL path, request headers, JSON keys and WebSocket messages are not inspected either; see [Architecture](./architecture.md#inspection-boundary-outbound-only).
