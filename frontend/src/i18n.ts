import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import { resources } from './locales'

i18n.use(initReactI18next).init({
  resources,
  lng: (typeof localStorage !== 'undefined' && localStorage.getItem('lang')) || 'en',
  fallbackLng: 'en',
  defaultNS: 't',
  interpolation: { escapeValue: false },
})

// Keep <html lang> in step with the UI language so screen readers pick the right voice (WCAG 3.1.1).
if (typeof document !== 'undefined') {
  document.documentElement.lang = i18n.language
  i18n.on('languageChanged', (lng) => {
    document.documentElement.lang = lng
  })
}

export default i18n

/** BCP-47 voice for read-aloud: Indian English, Hindi or Tamil. */
export const speechLang = (lang: string) => (lang === 'hi' ? 'hi-IN' : lang === 'ta' ? 'ta-IN' : 'en-IN')

export function speak(text: string, lang: string) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.lang = speechLang(lang)
  u.rate = 0.95
  window.speechSynthesis.speak(u)
}
