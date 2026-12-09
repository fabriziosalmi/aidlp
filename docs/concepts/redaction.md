# Redaction Engine

AI DLP Proxy uses a **pristine dual-pass redaction engine** (`src/dlp_engine.py`) designed to preserve NLP contextual accuracy, keep JSON payloads structurally valid, and protect the asynchronous proxy event loop under load.

## How it Works

Both extractors read the **unmodified original string**, then character offsets are merged and applied in a single left-to-right pass:

### 1. Static Extraction (FlashText)
- **Purpose**: Detects known secrets (API keys, internal project codenames, static tokens).
- **Source**: Keywords loaded from `terms.txt` or HashiCorp Vault (refreshed atomically every `dlp.reload_interval` seconds, default `60s`).
- **Performance**: Microseconds, independent of keyword count.
- **Output**: Character offset tuples `(start, end, "STATIC_TERM")`.

### 2. Machine Learning Extraction (Microsoft Presidio + SpaCy)
- **Purpose**: Detects contextual PII (`PERSON`, `EMAIL_ADDRESS`, `PHONE_NUMBER`, `CREDIT_CARD`, and other Presidio recognizers).
- **Isolation**: Inference is offloaded to a bounded `asyncio.Queue` (`ml_queue_maxsize: 1000`) served by persistent background workers (`ml_workers: 4`), supervised by a watchdog that respawns dead or stuck workers.
- **Contextual Integrity**: Because static terms are never substituted before NLP runs, SpaCy's contextual window stays 100% intact.

### 3. Span Merge and Single-Pass Substitution
1. **Overlap Resolution**: Offsets from both passes are sorted and collapsed into disjoint ranges in `O(N log N)` time (`_merge_spans`).
2. **Single-Pass Join**: Unredacted gaps between spans are copied and joined once with `dlp.replacement_token` (default `[REDACTED]`).

## Pipeline Diagram

![AI DLP Proxy pristine dual-pass redaction pipeline](/assets/aidlp-redaction-pipeline.svg)
