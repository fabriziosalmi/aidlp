<script setup lang="ts">
import { ref, computed } from 'vue'
import { useData } from 'vitepress'

const { lang } = useData()
const isIt = computed(() => (lang.value || '').toLowerCase().startsWith('it'))

const proxyHost = ref<'127.0.0.1' | '0.0.0.0'>('127.0.0.1')
const proxyPort = ref<number>(8080)
const metricsHost = ref<'127.0.0.1' | '0.0.0.0'>('127.0.0.1')
const metricsPort = ref<number>(9090)
const providerType = ref<'file' | 'vault'>('file')
const staticTermsFile = ref<string>('terms.txt')
const vaultUrl = ref<string>('https://vault.internal:8200')
const vaultPath = ref<string>('aidlp/terms')
const vaultTimeout = ref<number>(10)
const mlEnabled = ref<boolean>(true)
const mlThreshold = ref<number>(0.5)
const mlWorkers = ref<number>(4)
const mlTimeout = ref<number>(30)
const reloadInterval = ref<number>(60)
const degradeOnTimeout = ref<boolean>(false)
const replacementToken = ref<string>('[REDACTED]')

const outputTab = ref<'yaml' | 'env'>('yaml')
const copied = ref<boolean>(false)

const requiresAuth = computed(() => proxyHost.value !== '127.0.0.1')

const yamlOutput = computed(() => {
  const lines: string[] = [
    'proxy:',
    `  port: ${proxyPort.value}`,
    `  host: "${proxyHost.value}"`,
    `  metrics_port: ${metricsPort.value}`,
    `  metrics_host: "${metricsHost.value}"`,
  ]
  if (requiresAuth.value) {
    lines.push('  # Set via AIDLP_PROXY__AUTH_TOKEN in .env (required for non-loopback binds)')
  }
  lines.push('  upstream_insecure: false')
  lines.push('')
  lines.push('dlp:')
  lines.push(`  static_terms_file: "${staticTermsFile.value}"`)
  lines.push(`  ml_enabled: ${mlEnabled.value}`)
  lines.push(`  ml_threshold: ${mlThreshold.value.toFixed(2)}`)
  lines.push(`  ml_timeout: ${mlTimeout.value}.0`)
  lines.push(`  ml_workers: ${mlWorkers.value}`)
  lines.push('  ml_queue_maxsize: 1000')
  lines.push(`  reload_interval: ${reloadInterval.value}.0`)
  lines.push(`  degrade_to_static_on_ml_timeout: ${degradeOnTimeout.value}`)
  lines.push('  nlp_model: "en_core_web_sm"')
  lines.push(`  replacement_token: "${replacementToken.value.replace(/"/g, '\\"')}"`)
  lines.push('  secrets_provider:')
  lines.push(`    type: "${providerType.value}"`)
  if (providerType.value === 'vault') {
    lines.push('    vault:')
    lines.push(`      url: "${vaultUrl.value}"`)
    lines.push(`      path: "${vaultPath.value}"`)
    lines.push(`      timeout: ${vaultTimeout.value}.0`)
    lines.push('      # Provide token via AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN')
  }
  return lines.join('\n')
})

const envOutput = computed(() => {
  const lines: string[] = [
    `AIDLP_PROXY__HOST="${proxyHost.value}"`,
    `AIDLP_PROXY__PORT=${proxyPort.value}`,
    `AIDLP_PROXY__METRICS_HOST="${metricsHost.value}"`,
    `AIDLP_PROXY__METRICS_PORT=${metricsPort.value}`,
  ]
  if (requiresAuth.value) {
    lines.push('AIDLP_PROXY__AUTH_TOKEN="$(openssl rand -hex 32)"')
  }
  lines.push(`AIDLP_DLP__ML_ENABLED=${mlEnabled.value}`)
  lines.push(`AIDLP_DLP__ML_THRESHOLD=${mlThreshold.value.toFixed(2)}`)
  lines.push(`AIDLP_DLP__ML_WORKERS=${mlWorkers.value}`)
  lines.push(`AIDLP_DLP__ML_TIMEOUT=${mlTimeout.value}.0`)
  lines.push(`AIDLP_DLP__RELOAD_INTERVAL=${reloadInterval.value}.0`)
  lines.push(`AIDLP_DLP__DEGRADE_TO_STATIC_ON_ML_TIMEOUT=${degradeOnTimeout.value}`)
  lines.push(`AIDLP_DLP__REPLACEMENT_TOKEN="${replacementToken.value.replace(/"/g, '\\"')}"`)
  lines.push(`AIDLP_DLP__SECRETS_PROVIDER__TYPE="${providerType.value}"`)
  if (providerType.value === 'vault') {
    lines.push(`AIDLP_DLP__SECRETS_PROVIDER__VAULT__URL="${vaultUrl.value}"`)
    lines.push(`AIDLP_DLP__SECRETS_PROVIDER__VAULT__PATH="${vaultPath.value}"`)
    lines.push(`AIDLP_DLP__SECRETS_PROVIDER__VAULT__TIMEOUT=${vaultTimeout.value}.0`)
    lines.push('AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN="hvs.replace_with_vault_token"')
  } else {
    lines.push(`AIDLP_DLP__STATIC_TERMS_FILE="${staticTermsFile.value}"`)
  }
  return lines.join('\n')
})

const activeOutput = computed(() => (outputTab.value === 'yaml' ? yamlOutput.value : envOutput.value))

async function copyOutput() {
  try {
    await navigator.clipboard.writeText(activeOutput.value)
    copied.value = true
    window.setTimeout(() => {
      copied.value = false
    }, 1800)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <div class="aidlp-gen">
    <div class="aidlp-gen-head">
      <div>
        <div class="aidlp-kicker" style="margin-block-end: 0.25rem;">
          {{ isIt ? 'Generatore Interattivo' : 'Interactive Builder' }}
        </div>
        <h3 class="aidlp-gen-title">
          {{ isIt ? 'Genera una configurazione validata' : 'Generate a validated configuration' }}
        </h3>
      </div>
      <span class="aidlp-gen-badge">pydantic-settings strict</span>
    </div>

    <div class="aidlp-gen-grid">
      <!-- Controls -->
      <div class="aidlp-gen-controls">
        <div class="aidlp-field-row">
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Host Bind Proxy' : 'Proxy Bind Host' }}</span>
            <select v-model="proxyHost" class="aidlp-input">
              <option value="127.0.0.1">{{ isIt ? '127.0.0.1 (Loopback, default)' : '127.0.0.1 (Loopback, default)' }}</option>
              <option value="0.0.0.0">{{ isIt ? '0.0.0.0 (Container / Rete)' : '0.0.0.0 (Container / Network)' }}</option>
            </select>
          </label>
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Porta Proxy' : 'Proxy Port' }}</span>
            <input v-model.number="proxyPort" type="number" min="1" max="65535" class="aidlp-input" />
          </label>
        </div>

        <div v-if="requiresAuth" class="aidlp-gen-notice">
          <template v-if="isIt">
            Il bind su interfacce non-loopback richiede <strong>AIDLP_PROXY__AUTH_TOKEN</strong>, altrimenti il processo rifiuta l'avvio.
          </template>
          <template v-else>
            Non-loopback binds require <strong>AIDLP_PROXY__AUTH_TOKEN</strong> or startup aborts.
          </template>
        </div>

        <div class="aidlp-field-row">
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Provider Segreti' : 'Secrets Provider' }}</span>
            <select v-model="providerType" class="aidlp-input">
              <option value="file">{{ isIt ? 'File locale (terms.txt)' : 'Local file (terms.txt)' }}</option>
              <option value="vault">HashiCorp Vault (KV v2)</option>
            </select>
          </label>
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Intervallo Reload (s)' : 'Reload Interval (s)' }}</span>
            <input v-model.number="reloadInterval" type="number" min="5" max="3600" class="aidlp-input" />
          </label>
        </div>

        <div v-if="providerType === 'vault'" class="aidlp-field-row">
          <label class="aidlp-field">
            <span class="aidlp-field-label">Vault URL</span>
            <input v-model="vaultUrl" type="text" class="aidlp-input" />
          </label>
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Percorso Vault' : 'Vault Path' }}</span>
            <input v-model="vaultPath" type="text" class="aidlp-input" />
          </label>
        </div>

        <div class="aidlp-field-row">
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Soglia ML' : 'ML Confidence' }} ({{ mlThreshold.toFixed(2) }})</span>
            <input
              v-model.number="mlThreshold"
              type="range"
              min="0"
              max="1"
              step="0.05"
              :disabled="!mlEnabled"
              class="aidlp-range"
            />
          </label>
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Worker ML' : 'ML Workers' }}</span>
            <input
              v-model.number="mlWorkers"
              type="number"
              min="1"
              max="64"
              :disabled="!mlEnabled"
              class="aidlp-input"
            />
          </label>
        </div>

        <div class="aidlp-field-row">
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Token di sostituzione' : 'Replacement Token' }}</span>
            <input v-model="replacementToken" type="text" class="aidlp-input" />
          </label>
          <label class="aidlp-field">
            <span class="aidlp-field-label">{{ isIt ? 'Timeout ML (s)' : 'ML Timeout (s)' }}</span>
            <input
              v-model.number="mlTimeout"
              type="number"
              min="1"
              max="300"
              :disabled="!mlEnabled"
              class="aidlp-input"
            />
          </label>
        </div>

        <div class="aidlp-toggles">
          <label class="aidlp-check">
            <input v-model="mlEnabled" type="checkbox" />
            <span>{{ isIt ? 'Abilita rilevamento ML Presidio / SpaCy' : 'Enable Presidio / SpaCy ML detection' }}</span>
          </label>
          <label class="aidlp-check">
            <input v-model="degradeOnTimeout" type="checkbox" />
            <span>{{ isIt ? 'Degrada a solo-statico su timeout ML (riduce copertura)' : 'Degrade to static-only on ML timeout (reduces coverage)' }}</span>
          </label>
        </div>
      </div>

      <!-- Live Output -->
      <div class="aidlp-terminal">
        <div class="aidlp-terminal-head">
          <div class="aidlp-inspector-tabs" role="tablist" :aria-label="isIt ? 'Formato configurazione' : 'Configuration format'">
            <button
              type="button"
              role="tab"
              class="aidlp-tab"
              :aria-selected="outputTab === 'yaml'"
              @click="outputTab = 'yaml'"
            >
              config.yaml
            </button>
            <button
              type="button"
              role="tab"
              class="aidlp-tab"
              :aria-selected="outputTab === 'env'"
              @click="outputTab = 'env'"
            >
              {{ isIt ? 'Variabili (.env)' : 'Environment (.env)' }}
            </button>
          </div>
          <button type="button" class="aidlp-copy-btn" @click="copyOutput">
            {{ copied ? (isIt ? 'Copiato' : 'Copied') : (isIt ? 'Copia' : 'Copy') }}
          </button>
        </div>
        <pre><code>{{ activeOutput }}</code></pre>
      </div>
    </div>
  </div>
</template>
