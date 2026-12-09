<script setup lang="ts">
import { ref, computed } from 'vue'
import { withBase, useData } from 'vitepress'

const { lang } = useData()
const isIt = computed(() => (lang.value || '').toLowerCase().startsWith('it'))
const lp = (path: string) => withBase(isIt.value ? `/it${path}` : path)

interface InspectorCase {
  id: string
  label: string
  method: string
  status: string
  statusKind: 'ok' | 'block'
  inboundParts: Array<{ text: string; kind?: 'leak' | 'pii' }>
  outboundParts: Array<{ text: string; kind?: 'redacted' }>
  entities: string[]
  note: string
}

const cases = computed<InspectorCase[]>(() =>
  isIt.value
    ? [
        {
          id: 'json',
          label: 'Prompt JSON',
          method: 'POST /v1/chat/completions',
          status: '200 INOLTRATA',
          statusKind: 'ok',
          inboundParts: [
            { text: '{\n  "model": "gpt-4o",\n  "messages": [{\n    "role": "user",\n    "content": "Ruota chiave ' },
            { text: 'sk_prod_94f2a', kind: 'leak' },
            { text: ' per ' },
            { text: 'John Doe', kind: 'pii' },
            { text: ' (' },
            { text: 'john.doe@acme.io', kind: 'pii' },
            { text: ')"\n  }]\n}' },
          ],
          outboundParts: [
            { text: '{\n  "model": "gpt-4o",\n  "messages": [{\n    "role": "user",\n    "content": "Ruota chiave ' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ' per ' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ' (' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ')"\n  }]\n}' },
          ],
          entities: ['STATIC_TERM', 'PERSON', 'EMAIL_ADDRESS'],
          note: 'Le chiavi JSON restano intatte; entrambi i passaggi leggono la stringa originale.',
        },
        {
          id: 'query',
          label: 'Query String',
          method: 'GET /v1/search?q=...',
          status: '200 INOLTRATA',
          statusKind: 'ok',
          inboundParts: [
            { text: 'GET /v1/search?q=fattura+per+' },
            { text: 'Elena+Rossi', kind: 'pii' },
            { text: '&token=' },
            { text: 'internal_secret_42', kind: 'leak' },
          ],
          outboundParts: [
            { text: 'GET /v1/search?q=fattura+per+' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: '&token=' },
            { text: '[REDACTED]', kind: 'redacted' },
          ],
          entities: ['PERSON', 'STATIC_TERM'],
          note: 'Anche i parametri della query string vengono ispezionati e redatti.',
        },
        {
          id: 'auth',
          label: 'Auth Proxy',
          method: 'CONNECT api.openai.com:443',
          status: 'HEADER RIMOSSO',
          statusKind: 'ok',
          inboundParts: [
            { text: 'CONNECT api.openai.com:443 HTTP/1.1\nProxy-Authorization: Bearer ' },
            { text: 'aidlp_shared_secret', kind: 'leak' },
            { text: '\nContent-Type: application/json' },
          ],
          outboundParts: [
            { text: 'CONNECT api.openai.com:443 HTTP/1.1\n' },
            { text: '[Proxy-Authorization verificato e rimosso]', kind: 'redacted' },
            { text: '\nCertificato TLS upstream: VERIFICATO' },
          ],
          entities: ['CONSTANT_TIME_AUTH', 'TLS_1_2_MIN'],
          note: 'Le credenziali proxy non raggiungono mai l\'upstream; chiamanti non autenticati ricevono 407.',
        },
        {
          id: 'failclosed',
          label: 'Fail-Closed',
          method: 'POST /v1/messages (timeout ML)',
          status: '500 BLOCCATA',
          statusKind: 'block',
          inboundParts: [
            { text: '{\n  "model": "claude-sonnet",\n  "messages": [{ "role": "user", "content": "...payload esteso..." }]\n}\n\n# Analisi ML oltre dlp.ml_timeout (30s)' },
          ],
          outboundParts: [
            { text: 'HTTP/1.1 500 Internal Server Error\nContent-Type: application/json\n\n{"error": {"message": "DLP Policy Violation"}}' },
          ],
          entities: ['FAIL_CLOSED', 'X-Request-ID'],
          note: 'La policy di default blocca la richiesta invece di inoltrare dati non ispezionati.',
        },
      ]
    : [
        {
          id: 'json',
          label: 'JSON Prompt',
          method: 'POST /v1/chat/completions',
          status: '200 FORWARDED',
          statusKind: 'ok',
          inboundParts: [
            { text: '{\n  "model": "gpt-4o",\n  "messages": [{\n    "role": "user",\n    "content": "Rotate key ' },
            { text: 'sk_prod_94f2a', kind: 'leak' },
            { text: ' for ' },
            { text: 'John Doe', kind: 'pii' },
            { text: ' (' },
            { text: 'john.doe@acme.io', kind: 'pii' },
            { text: ')"\n  }]\n}' },
          ],
          outboundParts: [
            { text: '{\n  "model": "gpt-4o",\n  "messages": [{\n    "role": "user",\n    "content": "Rotate key ' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ' for ' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ' (' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: ')"\n  }]\n}' },
          ],
          entities: ['STATIC_TERM', 'PERSON', 'EMAIL_ADDRESS'],
          note: 'JSON keys stay intact; both passes read the pristine string.',
        },
        {
          id: 'query',
          label: 'Query String',
          method: 'GET /v1/search?q=...',
          status: '200 FORWARDED',
          statusKind: 'ok',
          inboundParts: [
            { text: 'GET /v1/search?q=billing+for+' },
            { text: 'Elena+Rossi', kind: 'pii' },
            { text: '&token=' },
            { text: 'internal_secret_42', kind: 'leak' },
          ],
          outboundParts: [
            { text: 'GET /v1/search?q=billing+for+' },
            { text: '[REDACTED]', kind: 'redacted' },
            { text: '&token=' },
            { text: '[REDACTED]', kind: 'redacted' },
          ],
          entities: ['PERSON', 'STATIC_TERM'],
          note: 'Query parameters are inspected alongside request bodies.',
        },
        {
          id: 'auth',
          label: 'Proxy Auth',
          method: 'CONNECT api.openai.com:443',
          status: 'HEADER STRIPPED',
          statusKind: 'ok',
          inboundParts: [
            { text: 'CONNECT api.openai.com:443 HTTP/1.1\nProxy-Authorization: Bearer ' },
            { text: 'aidlp_shared_secret', kind: 'leak' },
            { text: '\nContent-Type: application/json' },
          ],
          outboundParts: [
            { text: 'CONNECT api.openai.com:443 HTTP/1.1\n' },
            { text: '[Proxy-Authorization verified & stripped]', kind: 'redacted' },
            { text: '\nUpstream TLS certificate: VERIFIED' },
          ],
          entities: ['CONSTANT_TIME_AUTH', 'TLS_1_2_MIN'],
          note: 'Proxy credentials never reach upstream; unauthenticated callers get 407.',
        },
        {
          id: 'failclosed',
          label: 'Fail-Closed',
          method: 'POST /v1/messages (ML timeout)',
          status: '500 BLOCKED',
          statusKind: 'block',
          inboundParts: [
            { text: '{\n  "model": "claude-sonnet",\n  "messages": [{ "role": "user", "content": "...large payload..." }]\n}\n\n# ML stage exceeds dlp.ml_timeout (30s)' },
          ],
          outboundParts: [
            { text: 'HTTP/1.1 500 Internal Server Error\nContent-Type: application/json\n\n{"error": {"message": "DLP Policy Violation"}}' },
          ],
          entities: ['FAIL_CLOSED', 'X-Request-ID'],
          note: 'Default policy blocks on error instead of leaking uninspected prompts.',
        },
      ]
)

const activeCaseId = ref<string>('json')
const activeCase = computed(() => cases.value.find((c) => c.id === activeCaseId.value) ?? cases.value[0])

interface SnippetTab {
  id: string
  label: string
  code: string
}

const snippets = computed<SnippetTab[]>(() => [
  {
    id: 'docker',
    label: 'Docker Compose',
    code: isIt.value
      ? `cp .env.example .env   # imposta AIDLP_PROXY_AUTH_TOKEN e GF_SECURITY_ADMIN_PASSWORD
docker compose up --build -d

curl -x http://127.0.0.1:8080 \\
  --proxy-header "Proxy-Authorization: Bearer $AIDLP_PROXY_AUTH_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"prompt": "Contatta John Doe con super_secret_token"}' \\
  http://httpbin.org/post`
      : `cp .env.example .env   # set AIDLP_PROXY_AUTH_TOKEN and GF_SECURITY_ADMIN_PASSWORD
docker compose up --build -d

curl -x http://127.0.0.1:8080 \\
  --proxy-header "Proxy-Authorization: Bearer $AIDLP_PROXY_AUTH_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"prompt": "Contact John Doe with super_secret_token"}' \\
  http://httpbin.org/post`,
  },
  {
    id: 'local',
    label: isIt.value ? 'Locale (Poetry)' : 'Local Poetry',
    code: `git clone https://github.com/fabriziosalmi/aidlp.git
cd aidlp
poetry install
poetry run pip install --no-deps \\
  https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
poetry run aidlp start --port 8080`,
  },
  {
    id: 'health',
    label: isIt.value ? 'Probe /_health' : 'Health Probe',
    code: isIt.value
      ? `curl -s -x http://127.0.0.1:8080 http://aidlp/_health
# 200 OK se sano, 503 Service Unavailable se degradato:
{
  "status": "ok",
  "version": "4.0.7",
  "details": {
    "terms_loaded": true,
    "ml_workers_alive": 4
  }
}`
      : `curl -s -x http://127.0.0.1:8080 http://aidlp/_health
# 200 OK when healthy, 503 Service Unavailable when degraded:
{
  "status": "ok",
  "version": "4.0.7",
  "details": {
    "terms_loaded": true,
    "ml_workers_alive": 4
  }
}`,
  },
])

const activeSnippetId = ref<string>('docker')
const activeSnippet = computed(() => snippets.value.find((s) => s.id === activeSnippetId.value) ?? snippets.value[0])
const copied = ref(false)

async function copySnippet() {
  try {
    await navigator.clipboard.writeText(activeSnippet.value.code)
    copied.value = true
    window.setTimeout(() => {
      copied.value = false
    }, 1800)
  } catch {
    copied.value = false
  }
}

const guarantees = computed(() =>
  isIt.value
    ? [
        {
          index: '01',
          title: 'Estrazione Dual-Pass su Testo Intatto',
          body: 'Le regole statiche FlashText e il motore NLP Presidio/SpaCy leggono entrambi la stringa originale non modificata. Gli span sovrapposti vengono fusi in O(N log N) e applicati in un solo passaggio per preservare il contesto NLP.',
          spec: 'src/dlp_engine.py  |  _merge_spans()',
        },
        {
          index: '02',
          title: 'Attraversamento JSON AST-Safe',
          body: 'I payload JSON vengono analizzati ricorsivamente: la redazione agisce solo sui valori stringa, lasciando intatte chiavi, numeri e struttura dello schema per evitare errori 400 dalle API LLM.',
          spec: 'Deny-list binari  |  limite body 10 MiB',
        },
        {
          index: '03',
          title: 'Pool Worker ML Asincrono e Limitato',
          body: 'L\'inferenza Presidio gira su worker persistenti alimentati da una asyncio.Queue limitata. Un watchdog ricicla i worker bloccati oltre la soglia massima impedendo l\'esaurimento della capacità.',
          spec: 'dlp.ml_workers: 4  |  ml_queue_maxsize: 1000',
        },
        {
          index: '04',
          title: 'Autenticato e Loopback-First',
          body: 'Sia il proxy sia le metriche ascoltano su 127.0.0.1 di default. Esporre su interfacce instradabili senza proxy.auth_token blocca l\'avvio. I certificati TLS upstream sono sempre verificati.',
          spec: 'TLS 1.2+  |  Proxy-Authorization rimosso',
        },
        {
          index: '05',
          title: 'Hot-Reload Atomico e Circuit Breaker Vault',
          body: 'Un poller in background ogni 60 secondi aggiorna i termini da HashiCorp Vault (protetto da pybreaker e timeout) o da terms.txt tramite swap atomico del riferimento. La CLI crea sempre backup fsync terms.txt.bak.',
          spec: 'dlp.reload_interval: 60.0s  |  fsync durevole',
        },
        {
          index: '06',
          title: 'Fail-Closed di Default',
          body: 'Qualsiasi errore del motore o timeout ML restituisce un JSON 500 strutturato (DLP Policy Violation) invece di inoltrare dati non controllati. La degradazione solo-statico è rigorosamente opt-in.',
          spec: 'degrade_to_static_on_ml_timeout: false',
        },
      ]
    : [
        {
          index: '01',
          title: 'Pristine Dual-Pass Extraction',
          body: 'FlashText static rules and Presidio/SpaCy NLP both read the unmodified input string. Overlapping offsets are merged in O(N log N) and applied in one left-to-right pass so NLP context stays intact.',
          spec: 'src/dlp_engine.py  |  _merge_spans()',
        },
        {
          index: '02',
          title: 'JSON AST-Safe Traversal',
          body: 'JSON bodies are parsed recursively so redaction touches string values only. Keys, numbers, and schema structure remain untouched, preventing 400 Bad Request errors from LLM APIs.',
          spec: 'Deny-list binary filter  |  10 MiB body limit',
        },
        {
          index: '03',
          title: 'Bounded Async ML Worker Pool',
          body: 'Presidio inference runs inside persistent background workers fed by a bounded asyncio.Queue. A watchdog recycles workers that exceed the hard ceiling so pathological inputs never drain capacity.',
          spec: 'dlp.ml_workers: 4  |  ml_queue_maxsize: 1000',
        },
        {
          index: '04',
          title: 'Authenticated & Loopback-First',
          body: 'Both proxy and metrics bind 127.0.0.1 by default. Binding a routable interface without proxy.auth_token is refused at startup. Upstream TLS certificates are verified by default.',
          spec: 'TLS 1.2+  |  Proxy-Authorization stripped',
        },
        {
          index: '05',
          title: 'Atomic Hot-Reload & Vault Breaker',
          body: 'A 60-second background poller refreshes terms from HashiCorp Vault (guarded by pybreaker and timeout) or terms.txt (mtime/size stat) via atomic reference swap. CLI writes snapshot to terms.txt.bak.',
          spec: 'dlp.reload_interval: 60.0s  |  fsync durable',
        },
        {
          index: '06',
          title: 'Fail-Closed by Default',
          body: 'Any engine error or ML timeout returns a structured JSON 500 (DLP Policy Violation) rather than forwarding uninspected data. Static-only degradation on ML timeout is strictly opt-in.',
          spec: 'degrade_to_static_on_ml_timeout: false',
        },
      ]
)

const metrics = computed(() =>
  isIt.value
    ? [
        {
          name: 'dlp_flows_seen_total / dlp_requests_total / dlp_redacted_total',
          desc: 'Funnel completo da ogni flusso intercettato fino alle richieste ispezionate e redatte.',
        },
        {
          name: 'dlp_pii_detected_total{type}',
          desc: 'Entità PII rilevate suddivise per tipo Presidio (es. PERSON, EMAIL_ADDRESS).',
        },
        {
          name: 'dlp_latency_seconds',
          desc: 'Istogramma della latenza di ispezione DLP da 5ms a 10s.',
        },
        {
          name: 'dlp_terms_last_reload_success_timestamp_seconds',
          desc: 'Timestamp Unix dell\'ultimo caricamento riuscito da Vault o file per alert di staleness.',
        },
        {
          name: 'dlp_ml_workers_alive / dlp_ml_worker_restarts_total',
          desc: 'Conteggio dei worker attivi e riavvii del watchdog in caso di inferenza bloccata.',
        },
      ]
    : [
        {
          name: 'dlp_flows_seen_total / dlp_requests_total / dlp_redacted_total',
          desc: 'Full funnel from every intercepted flow to inspected and redacted requests.',
        },
        {
          name: 'dlp_pii_detected_total{type}',
          desc: 'Detected PII entities broken down by Presidio recognizer type (e.g. PERSON, EMAIL_ADDRESS).',
        },
        {
          name: 'dlp_latency_seconds',
          desc: 'Histogram of DLP inspection latency from 5ms to 10s.',
        },
        {
          name: 'dlp_terms_last_reload_success_timestamp_seconds',
          desc: 'Unix timestamp of the last successful Vault or file term refresh for staleness alerting.',
        },
        {
          name: 'dlp_ml_workers_alive / dlp_ml_worker_restarts_total',
          desc: 'Live worker count and watchdog restarts when an inference exceeds its ceiling.',
        },
      ]
)
</script>

<template>
  <div class="aidlp-page">
    <!-- Hero -->
    <section class="aidlp-hero">
      <div class="aidlp-container aidlp-hero-grid">
        <div>
          <div class="aidlp-eyebrow">
            <span class="aidlp-eyebrow-dot" aria-hidden="true"></span>
            <span>{{ isIt ? 'Proxy di Sicurezza LLM Open-Source · v4.0.7' : 'Open-Source LLM Security Proxy · v4.0.7' }}</span>
          </div>

          <h1 class="aidlp-hero-title">
            <template v-if="isIt">
              Ferma i dati sensibili prima che raggiungano gli <span class="aidlp-hero-title-accent">LLM esterni</span>.
            </template>
            <template v-else>
              Stop sensitive data before it reaches <span class="aidlp-hero-title-accent">external LLMs</span>.
            </template>
          </h1>

          <p class="aidlp-hero-lead">
            <template v-if="isIt">
              <strong>aidlp</strong> è un gateway Data Loss Prevention HTTP/HTTPS outbound-only basato su mitmproxy, FlashText e Microsoft Presidio. Intercetta le richieste verso provider LLM esterni, redige segreti e PII senza rompere gli schemi JSON e applica policy fail-closed in caso di errore. Le risposte LLM transitano senza buffering.
            </template>
            <template v-else>
              <strong>aidlp</strong> is an outbound-only HTTP/HTTPS Data Loss Prevention gateway built on mitmproxy, FlashText, and Microsoft Presidio. It intercepts requests before they reach external LLM providers, redacts secrets and PII without breaking JSON schemas, and fails closed on error. Responses from LLMs pass through unbuffered.
            </template>
          </p>

          <div class="aidlp-actions">
            <a class="aidlp-btn aidlp-btn-primary" :href="lp('/guide/getting-started')">
              {{ isIt ? 'Inizia ora' : 'Get Started' }}
            </a>
            <a class="aidlp-btn aidlp-btn-secondary" :href="lp('/guide/architecture')">
              {{ isIt ? 'Architettura' : 'Read Architecture' }}
            </a>
            <a
              class="aidlp-btn aidlp-btn-secondary"
              href="https://github.com/fabriziosalmi/aidlp"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ isIt ? 'Repository GitHub' : 'GitHub Repository' }}
            </a>
          </div>

          <div class="aidlp-meta-strip">
            <span class="aidlp-meta-item">Python 3.12+</span>
            <span class="aidlp-meta-item">{{ isIt ? 'Licenza MIT' : 'MIT License' }}</span>
            <span class="aidlp-meta-item">{{ isIt ? 'Immagini Docker firmate Cosign' : 'Cosign-Signed Docker Images' }}</span>
            <span class="aidlp-meta-item">{{ isIt ? 'Prometheus e Log JSON' : 'Prometheus & JSON Logs' }}</span>
          </div>
        </div>

        <!-- Interactive Redaction Inspector -->
        <div class="aidlp-inspector" :aria-label="isIt ? 'Anteprima interattiva della redazione' : 'Interactive redaction preview'">
          <div class="aidlp-inspector-bar">
            <div class="aidlp-inspector-tabs" role="tablist" :aria-label="isIt ? 'Scenari di ispezione' : 'Inspection scenarios'">
              <button
                v-for="item in cases"
                :key="item.id"
                type="button"
                role="tab"
                class="aidlp-tab"
                :aria-selected="activeCase.id === item.id"
                @click="activeCaseId = item.id"
              >
                {{ item.label }}
              </button>
            </div>
            <span
              class="aidlp-status-pill"
              :class="activeCase.statusKind === 'ok' ? 'aidlp-status-ok' : 'aidlp-status-block'"
            >
              {{ activeCase.status }}
            </span>
          </div>

          <div class="aidlp-inspector-body" role="tabpanel">
            <div>
              <div class="aidlp-io-label">
                <span>{{ isIt ? 'Richiesta in ingresso' : 'Inbound Request' }}</span>
                <span>{{ activeCase.method }}</span>
              </div>
              <pre class="aidlp-code-box"><template v-for="(part, idx) in activeCase.inboundParts" :key="idx"><span v-if="part.kind === 'leak'" class="aidlp-hl-leak">{{ part.text }}</span><span v-else-if="part.kind === 'pii'" class="aidlp-hl-pii">{{ part.text }}</span><template v-else>{{ part.text }}</template></template></pre>
            </div>

            <div>
              <div class="aidlp-io-label">
                <span class="aidlp-io-label-out">{{ isIt ? 'Output del gateway' : 'Gateway Output' }}</span>
                <span>{{ isIt ? 'Sostituzione in un passaggio' : 'Single-Pass Substitution' }}</span>
              </div>
              <pre
                class="aidlp-code-box"
                :class="activeCase.statusKind === 'ok' ? 'aidlp-code-box-out' : 'aidlp-code-box-block'"
              ><template v-for="(part, idx) in activeCase.outboundParts" :key="idx"><span v-if="part.kind === 'redacted'" class="aidlp-hl-redacted">{{ part.text }}</span><template v-else>{{ part.text }}</template></template></pre>
            </div>

            <div class="aidlp-inspector-foot">
              <div class="aidlp-tag-row">
                <span v-for="ent in activeCase.entities" :key="ent" class="aidlp-entity-tag">{{ ent }}</span>
              </div>
              <span>{{ activeCase.note }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Architecture Diagrams -->
    <section class="aidlp-section">
      <div class="aidlp-container">
        <div class="aidlp-section-head">
          <p class="aidlp-kicker">{{ isIt ? 'Architettura' : 'Architecture' }}</p>
          <h2 class="aidlp-section-title">
            {{ isIt ? 'Progettato per ispezionare il traffico senza corrompere payload né bloccare l\'event loop' : 'Designed to inspect traffic without corrupting payloads or stalling event loops' }}
          </h2>
          <p class="aidlp-section-desc">
            {{ isIt ? 'Le richieste transitano da mitmproxy con TLS 1.2+ minimo e verifica constant-time di Proxy-Authorization. L\'inferenza NLP gira su un pool di worker asincroni limitato mentre il matching statico legge da un trie FlashText sostituito atomicamente.' : 'Requests enter through mitmproxy with TLS 1.2+ minimum and constant-time Proxy-Authorization checks. Text extraction offloads NLP inference to a bounded worker pool while static keyword matching reads from an atomically swapped FlashText trie.' }}
          </p>
        </div>

        <div class="aidlp-diagram-stack">
          <figure class="aidlp-diagram-frame">
            <img
              :src="withBase('/assets/aidlp-architecture.svg')"
              :alt="isIt ? 'Architettura di sistema AI DLP Proxy' : 'AI DLP Proxy system architecture'"
              width="1200"
              height="540"
              loading="lazy"
            />
          </figure>
          <figure class="aidlp-diagram-frame">
            <img
              :src="withBase('/assets/aidlp-redaction-pipeline.svg')"
              :alt="isIt ? 'Pipeline di redazione dual-pass su testo intatto' : 'Pristine dual-pass redaction pipeline'"
              width="1200"
              height="420"
              loading="lazy"
            />
          </figure>
        </div>
      </div>
    </section>

    <!-- Core Engineering Guarantees -->
    <section class="aidlp-section aidlp-section-alt">
      <div class="aidlp-container">
        <div class="aidlp-section-head">
          <p class="aidlp-kicker">{{ isIt ? 'Garanzie di Ingegneria' : 'Engineering Guarantees' }}</p>
          <h2 class="aidlp-section-title">
            {{ isIt ? 'Default sicuri verificati da test automatici' : 'Hardened defaults verified by automated tests' }}
          </h2>
          <p class="aidlp-section-desc">
            {{ isIt ? 'Ogni controllo di sicurezza è applicato nel codice e verificato in CI: validazione rigorosa pydantic-settings, esecuzione container non-root, digest fissati, scansione OSV e probe /_health sullo stato reale.' : 'Every security control is enforced in code and covered in CI: strict pydantic-settings validation, non-root container execution, pinned digests, OSV scanning, and real-state health probes.' }}
          </p>
        </div>

        <div class="aidlp-cards">
          <article v-for="item in guarantees" :key="item.index" class="aidlp-card">
            <span class="aidlp-card-index">{{ item.index }}</span>
            <h3 class="aidlp-card-title">{{ item.title }}</h3>
            <p class="aidlp-card-body">{{ item.body }}</p>
            <div class="aidlp-card-spec">{{ item.spec }}</div>
          </article>
        </div>
      </div>
    </section>

    <!-- Quickstart & Observability -->
    <section class="aidlp-section">
      <div class="aidlp-container">
        <div class="aidlp-section-head">
          <p class="aidlp-kicker">{{ isIt ? 'Deploy e Osservabilità' : 'Deploy & Observe' }}</p>
          <h2 class="aidlp-section-title">
            {{ isIt ? 'Operativo in due minuti, visibilità totale sui guasti silenziosi' : 'Run locally in two minutes, monitor every quiet failure' }}
          </h2>
          <p class="aidlp-section-desc">
            <template v-if="isIt">
              Avvia con Docker Compose (vincolato a loopback, segreti obbligatori via <code>.env</code>, dashboard Grafana pre-provisionata) oppure con Poetry. Ogni flusso, redazione, riavvio worker e fallimento reload viene esportato su Prometheus su <code>127.0.0.1:9090</code>.
            </template>
            <template v-else>
              Start with Docker Compose (loopback-bound, secrets required via <code>.env</code>, pre-provisioned Grafana dashboard) or local Poetry. Every flow, redaction, worker restart, and term reload failure is exported to Prometheus on <code>127.0.0.1:9090</code>.
            </template>
          </p>
        </div>

        <div class="aidlp-split">
          <div class="aidlp-terminal">
            <div class="aidlp-terminal-head">
              <div class="aidlp-inspector-tabs" role="tablist" :aria-label="isIt ? 'Comandi di deploy' : 'Deployment commands'">
                <button
                  v-for="tab in snippets"
                  :key="tab.id"
                  type="button"
                  role="tab"
                  class="aidlp-tab"
                  :aria-selected="activeSnippet.id === tab.id"
                  @click="activeSnippetId = tab.id"
                >
                  {{ tab.label }}
                </button>
              </div>
              <button type="button" class="aidlp-copy-btn" @click="copySnippet">
                {{ copied ? (isIt ? 'Copiato' : 'Copied') : (isIt ? 'Copia' : 'Copy') }}
              </button>
            </div>
            <pre><code>{{ activeSnippet.code }}</code></pre>
          </div>

          <div class="aidlp-metrics-list">
            <div v-for="m in metrics" :key="m.name" class="aidlp-metric-row">
              <div class="aidlp-metric-name">{{ m.name }}</div>
              <div class="aidlp-metric-desc">{{ m.desc }}</div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Bottom CTA -->
    <section class="aidlp-section aidlp-section-alt">
      <div class="aidlp-container">
        <div class="aidlp-cta-box">
          <div>
            <p class="aidlp-kicker">{{ isIt ? 'Documentazione' : 'Documentation' }}</p>
            <h2 class="aidlp-section-title">
              {{ isIt ? 'Pronto a mettere aidlp davanti ai tuoi endpoint LLM?' : 'Ready to place aidlp in front of your LLM endpoints?' }}
            </h2>
            <p class="aidlp-section-desc">
              {{ isIt ? 'Consulta il generatore interattivo di configurazione, la guida a HashiCorp Vault e le note di rilascio.' : 'Review the interactive configuration builder, Vault integration guide, and upgrade notes.' }}
            </p>
          </div>
          <div class="aidlp-actions" style="margin-block-end: 0;">
            <a class="aidlp-btn aidlp-btn-primary" :href="lp('/guide/getting-started')">
              {{ isIt ? 'Avvio rapido' : 'Getting Started' }}
            </a>
            <a class="aidlp-btn aidlp-btn-secondary" :href="lp('/reference/config')">
              {{ isIt ? 'Configurazione' : 'Config Reference' }}
            </a>
            <a class="aidlp-btn aidlp-btn-secondary" :href="withBase('/CHANGELOG')">
              Changelog
            </a>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
