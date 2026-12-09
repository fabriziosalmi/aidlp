# Risoluzione problemi

Problemi comuni e soluzioni per l'esecuzione di AI DLP Proxy.

::: danger ATTENZIONE
**Non condividere mai la chiave privata della CA (`mitmproxy-ca.pem`) generata dal proxy.** Chiunque disponga di questa chiave può intercettare e decifrare il tuo traffico.
:::

## Problemi SSL/TLS

### "Certificate Verify Failed"
Poiché il proxy ispeziona il traffico HTTPS, firma i certificati con la propria Certificate Authority (CA). I client devono fidarsi del certificato pubblico della CA (`~/.mitmproxy/mitmproxy-ca-cert.pem`).

- **macOS**: apri il file `.pem`, aggiungilo al portachiavi "Sistema" e imposta "Fidati sempre".
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo cp ~/.mitmproxy/mitmproxy-ca-cert.pem /usr/local/share/ca-certificates/mitmproxy.crt
  sudo update-ca-certificates
  ```

### Upstream con CA privata
Dalla `2.0.0` la verifica dei certificati dei server upstream è **attiva di default**. Se devi raggiungere un endpoint interno con certificato self-signed, installa la CA sull'host oppure abilita esplicitamente `proxy.upstream_insecure: true` (sconsigliato su Internet pubblico).

## Errori comuni

### "Address already in use"
La porta configurata (`8080` o `9090`) è già occupata. Verifica con `lsof -i :8080` oppure modifica `proxy.port` / `proxy.metrics_port`.

### "Model not found"
L'immagine Docker ufficiale include solo `en_core_web_sm` per evitare ~800 MB di bloat. Per installare il modello in locale usa sempre `--no-deps`:
```bash
poetry run pip install --no-deps \
  https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

### Latenza elevata
- Usa `en_core_web_sm` in produzione.
- Aggiungi parole chiave ad alta frequenza in `terms.txt` o Vault.
- Aumenta `dlp.ml_workers` in base ai core CPU disponibili.
