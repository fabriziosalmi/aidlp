import { defineConfig } from 'vitepress'

const autoLocaleScript = `(function(){try{var b='/aidlp/',p=location.pathname,k='aidlp-lang',pref=localStorage.getItem(k);if(pref==='en'||pref==='it')return;if(p!==b&&p!==b+'index.html')return;var ls=(navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language||'']).map(function(l){return String(l).toLowerCase()});var isIt=ls.some(function(l){return l==='it'||l.indexOf('it-')===0});var tz='';try{tz=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(e){}if(isIt||tz==='Europe/Rome'||tz==='Europe/Vatican'||tz==='Europe/San_Marino'){location.replace(b+'it/'+location.search+location.hash)}}catch(e){}})();`

export default defineConfig({
    title: "AI DLP Proxy",
    description: "Real-time HTTP/HTTPS Data Loss Prevention proxy for LLM endpoints",
    base: '/aidlp/',
    // The hostname carries the base path on purpose: VitePress joins it with each
    // page's route, so without it every URL in the sitemap would point at a 404.
    sitemap: { hostname: 'https://fabriziosalmi.github.io/aidlp/' },
    head: [
    // Everything this site loads is first-party. 'unsafe-inline' is required
    // because VitePress emits an inline appearance script and inline styles.
    // Applied to the built site only: `vitepress dev` serves HMR over a
    // websocket, which a strict connect-src would block as soon as the dev
    // server is not same-origin (--host, or a custom server.hmr.port).
    ...(process.env.NODE_ENV === 'production'
      ? [
          [
            'meta',
            {
              'http-equiv': 'Content-Security-Policy',
              content:
                "default-src 'self'; script-src 'self' 'unsafe-inline'; " +
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; " +
                "font-src 'self'; connect-src 'self'; base-uri 'self'; form-action 'self'",
            },
          ] as [string, Record<string, string>],
        ]
      : []),
        ['script', {}, autoLocaleScript],
        ['meta', { property: 'og:image', content: 'https://fabriziosalmi.github.io/aidlp/assets/aidlp-hero.svg' }],
        ['meta', { property: 'og:title', content: 'AI DLP Proxy' }],
        ['meta', { property: 'og:description', content: 'Real-time HTTP/HTTPS Data Loss Prevention proxy for LLM endpoints' }],
        ['link', { rel: 'icon', type: 'image/svg+xml', href: '/aidlp/favicon.svg' }]
    ],

    locales: {
        root: {
            label: 'English',
            lang: 'en-US',
            themeConfig: {
                nav: [
                    { text: 'Home', link: '/' },
                    { text: 'Guide', link: '/guide/getting-started' },
                    { text: 'Reference', link: '/reference/config' },
                    { text: 'Changelog', link: '/CHANGELOG' }
                ],
                sidebar: [
                    {
                        text: 'Introduction',
                        items: [
                            { text: 'What is AI DLP Proxy?', link: '/guide/introduction' },
                            { text: 'Architecture', link: '/guide/architecture' },
                            { text: 'Getting Started', link: '/guide/getting-started' },
                            { text: 'Deployment', link: '/guide/deployment' },
                            { text: 'Troubleshooting', link: '/guide/troubleshooting' }
                        ]
                    },
                    {
                        text: 'Core Concepts',
                        items: [
                            { text: 'Redaction Engine', link: '/concepts/redaction' },
                            { text: 'Secrets Management', link: '/concepts/secrets' }
                        ]
                    },
                    {
                        text: 'Configuration',
                        items: [
                            { text: 'Config Reference', link: '/reference/config' },
                            { text: 'Metrics', link: '/reference/metrics' }
                        ]
                    },
                    {
                        text: 'Project Info',
                        items: [
                            { text: 'Contributing', link: '/CONTRIBUTING' },
                            { text: 'Security', link: '/SECURITY' },
                            { text: 'Changelog', link: '/CHANGELOG' },
                            { text: 'Load Testing Report', link: '/load_testing_report' },
                            { text: 'Privacy & Legal', link: 'https://fabriziosalmi.github.io/privacy' }
                        ]
                    }
                ]
            }
        },
        it: {
            label: 'Italiano',
            lang: 'it-IT',
            link: '/it/',
            title: 'AI DLP Proxy',
            description: 'Proxy HTTP/HTTPS di Data Loss Prevention in tempo reale per endpoint LLM',
            themeConfig: {
                footer: {
                    message: '<a href="https://fabriziosalmi.github.io/privacy">Privacy e note legali</a>',
                },
                langMenuLabel: 'Cambia lingua',
                returnToTopLabel: 'Torna in cima',
                sidebarMenuLabel: 'Menu',
                darkModeSwitchLabel: 'Aspetto',
                outline: { label: 'In questa pagina' },
                docFooter: { prev: 'Pagina precedente', next: 'Pagina successiva' },
                nav: [
                    { text: 'Home', link: '/it/' },
                    { text: 'Guida', link: '/it/guide/getting-started' },
                    { text: 'Riferimento', link: '/it/reference/config' },
                    { text: 'Changelog', link: '/CHANGELOG' }
                ],
                sidebar: [
                    {
                        text: 'Introduzione',
                        items: [
                            { text: 'Cos\'è AI DLP Proxy?', link: '/it/guide/introduction' },
                            { text: 'Architettura', link: '/it/guide/architecture' },
                            { text: 'Avvio rapido', link: '/it/guide/getting-started' },
                            { text: 'Deployment', link: '/it/guide/deployment' },
                            { text: 'Risoluzione problemi', link: '/it/guide/troubleshooting' }
                        ]
                    },
                    {
                        text: 'Concetti chiave',
                        items: [
                            { text: 'Motore di redazione', link: '/it/concepts/redaction' },
                            { text: 'Gestione dei segreti', link: '/it/concepts/secrets' }
                        ]
                    },
                    {
                        text: 'Configurazione',
                        items: [
                            { text: 'Riferimento configurazione', link: '/it/reference/config' },
                            { text: 'Metriche Prometheus', link: '/it/reference/metrics' }
                        ]
                    },
                    {
                        text: 'Progetto',
                        items: [
                            { text: 'Contribuire', link: '/CONTRIBUTING' },
                            { text: 'Sicurezza', link: '/SECURITY' },
                            { text: 'Changelog', link: '/CHANGELOG' },
                            { text: 'Report Load Testing', link: '/load_testing_report' },
                            { text: 'Privacy e note legali', link: 'https://fabriziosalmi.github.io/privacy' }
                        ]
                    }
                ]
            }
        }
    },

    themeConfig: {
        logo: '/logo.svg',
        siteTitle: 'AI DLP Proxy',
        footer: {
          message:
            '<a href="https://fabriziosalmi.github.io/privacy">Privacy &amp; legal</a>',
        },
        search: {
            provider: 'local'
        },
        socialLinks: [
            { icon: 'github', link: 'https://github.com/fabriziosalmi/aidlp' }
        ]
    }
})
