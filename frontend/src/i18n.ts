import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

const resources = {
  en: {
    t: {
      appName: 'FlashCash',
      tagline: 'Find the signal. Ignore the noise.',
      road: 'The Investing Road',
      judgeMode: 'Judge Mode',
      disclosure: 'Education, not investment advice · Paper trades only · Forecasts are probabilities, not promises',
      start: 'Start the journey',
      readToMe: 'Read to me',
      s0: 'Why invest?', s0d: 'Money that sits still loses value',
      s1: 'Time Machine', s1d: 'Feel compounding',
      s2: 'Know Yourself', s2d: 'Feel risk',
      s3: 'Meet the Desk', s3d: 'Watch AI research live',
      s4: 'Company Story', s4d: 'What you would own',
      s5: 'Debate Arena', s5d: 'Bull vs Bear',
      s6: 'The Forecast', s6d: 'What 62% really means',
      s7: 'Noise Filter', s7d: 'Spot the trap',
      s8: 'Build Portfolio', s8d: 'Diversify within limits',
      s9: 'Weather the Storm', s9d: 'Stress test',
      s10: 'Report Card', s10d: 'Learn from outcomes',
    },
  },
  hi: {
    t: {
      appName: 'फ्लैशकैश',
      tagline: 'शोर को छोड़ें, संकेत को पहचानें।',
      road: 'निवेश की राह',
      judgeMode: 'जज मोड',
      disclosure: 'शिक्षा के लिए, निवेश सलाह नहीं · केवल पेपर ट्रेड · अनुमान संभावनाएँ हैं, वादे नहीं',
      start: 'यात्रा शुरू करें',
      readToMe: 'सुनाइए',
      s0: 'निवेश क्यों?', s0d: 'रुका हुआ पैसा मूल्य खोता है',
      s1: 'टाइम मशीन', s1d: 'चक्रवृद्धि को महसूस करें',
      s2: 'खुद को जानें', s2d: 'जोखिम को महसूस करें',
      s3: 'डेस्क से मिलें', s3d: 'AI रिसर्च लाइव देखें',
      s4: 'कंपनी की कहानी', s4d: 'आप क्या खरीद रहे हैं',
      s5: 'बहस का मैदान', s5d: 'तेजड़िया बनाम मंदड़िया',
      s6: 'पूर्वानुमान', s6d: '62% का असली मतलब',
      s7: 'शोर फ़िल्टर', s7d: 'जाल पहचानें',
      s8: 'पोर्टफोलियो बनाएँ', s8d: 'सीमाओं में विविधता',
      s9: 'तूफ़ान झेलें', s9d: 'स्ट्रेस टेस्ट',
      s10: 'रिपोर्ट कार्ड', s10d: 'नतीजों से सीखें',
    },
  },
  ta: {
    t: {
      appName: 'ஃபிளாஷ்கேஷ்',
      tagline: 'இரைச்சலை விடுங்கள், சிக்னலைக் கண்டறியுங்கள்.',
      road: 'முதலீட்டுப் பாதை',
      judgeMode: 'நடுவர் பயன்முறை',
      disclosure: 'கல்விக்காக மட்டும், முதலீட்டு ஆலோசனை அல்ல · காகித வர்த்தகம் மட்டுமே · கணிப்புகள் வாக்குறுதிகள் அல்ல',
      start: 'பயணத்தைத் தொடங்குங்கள்',
      readToMe: 'படித்துக் காட்டு',
      s0: 'ஏன் முதலீடு?', s0d: 'சும்மா இருக்கும் பணம் மதிப்பிழக்கும்',
      s1: 'கால இயந்திரம்', s1d: 'கூட்டு வட்டியை உணருங்கள்',
      s2: 'உங்களை அறியுங்கள்', s2d: 'அபாயத்தை உணருங்கள்',
      s3: 'டெஸ்க்கை சந்தியுங்கள்', s3d: 'AI ஆய்வை நேரலையில் பாருங்கள்',
      s4: 'நிறுவனக் கதை', s4d: 'நீங்கள் எதை வைத்திருப்பீர்கள்',
      s5: 'விவாத அரங்கம்', s5d: 'காளை vs கரடி',
      s6: 'கணிப்பு', s6d: '62% என்பதன் உண்மையான பொருள்',
      s7: 'இரைச்சல் வடிகட்டி', s7d: 'பொறியைக் கண்டறியுங்கள்',
      s8: 'போர்ட்ஃபோலியோ', s8d: 'வரம்புக்குள் பல்வகைப்படுத்தல்',
      s9: 'புயலைத் தாங்குங்கள்', s9d: 'அழுத்த சோதனை',
      s10: 'மதிப்பெண் அட்டை', s10d: 'முடிவுகளிலிருந்து கற்றல்',
    },
  },
}

i18n.use(initReactI18next).init({
  resources,
  lng: localStorage.getItem('lang') || 'en',
  fallbackLng: 'en',
  defaultNS: 't',
  interpolation: { escapeValue: false },
})

export default i18n

export function speak(text: string, lang: string) {
  if (!('speechSynthesis' in window)) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.lang = lang === 'hi' ? 'hi-IN' : lang === 'ta' ? 'ta-IN' : 'en-IN'
  u.rate = 0.95
  window.speechSynthesis.speak(u)
}
