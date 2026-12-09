import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import LandingPage from './components/LandingPage.vue'
import ConfigGenerator from './components/ConfigGenerator.vue'
import './custom.css'

export default {
  extends: DefaultTheme,
  enhanceApp({ app, router }) {
    app.component('LandingPage', LandingPage)
    app.component('ConfigGenerator', ConfigGenerator)

    if (typeof window !== 'undefined') {
      // Persist manual language switches so auto-detection never overrides user choice.
      let lastLocale = window.location.pathname.startsWith('/aidlp/it/') ? 'it' : 'en'
      router.onAfterRouteChanged = (to: string) => {
        const nextLocale = to.startsWith('/aidlp/it/') || to.startsWith('/it/') ? 'it' : 'en'
        if (nextLocale !== lastLocale) {
          try {
            window.localStorage.setItem('aidlp-lang', nextLocale)
          } catch {
            // Ignore storage errors in private browsing modes.
          }
          lastLocale = nextLocale
        }
      }
    }
  },
} satisfies Theme
