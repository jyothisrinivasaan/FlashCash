import { lazy, Suspense } from 'react'
import { NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useQuery } from '@tanstack/react-query'
import { Gavel, Map, Radio } from 'lucide-react'
import { api } from './api'
import Chat from './pages/Chat'
import Logo from './components/Logo'

// The chat home loads first; every other page is code-split and fetched on first visit.
const Road = lazy(() => import('./pages/Road'))
const TimeMachine = lazy(() => import('./pages/TimeMachine'))
const KnowYourself = lazy(() => import('./pages/KnowYourself'))
const Desk = lazy(() => import('./pages/Desk'))
const NoiseFilter = lazy(() => import('./pages/NoiseFilter'))
const Portfolio = lazy(() => import('./pages/Portfolio'))
const Judge = lazy(() => import('./pages/Judge'))
const MemoPage = lazy(() => import('./pages/MemoPage'))
const Graph = lazy(() => import('./pages/Graph'))

export default function App() {
  const { t, i18n } = useTranslation()
  const nav = useNavigate()
  const health = useQuery({ queryKey: ['health'], queryFn: api.health, refetchInterval: 30_000 })

  const setLang = (l: string) => {
    i18n.changeLanguage(l)
    localStorage.setItem('lang', l)
  }

  return (
    <div className="min-h-full flex flex-col">
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <header className="sticky top-0 z-30" role="banner">
        <div className="mx-auto max-w-7xl px-5 h-14 flex items-center gap-4">
          <button onClick={() => nav('/')} className="flex items-center gap-2 font-extrabold tracking-tight text-lg">
            <Logo size={28} />
            {t('appName')}
          </button>
          <nav aria-label="Main" className="hidden md:flex items-center gap-1 text-sm text-slate-400">
            {[
              ['/', 'Chat'],
              ['/desk/TCS', 'Reports'],
              ['/portfolio', 'Portfolio'],
              ['/graph', 'Graph'],
            ].map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) => `px-3 py-1.5 rounded-lg ${isActive ? 'bg-white/10 text-white' : ''}`}
              >
                {label}
              </NavLink>
            ))}
            <NavLink
              to="/tour"
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-lg flex items-center gap-1.5 ${isActive ? 'bg-white/10 text-white' : ''}`
              }
            >
              <Map size={14} /> New to investing?
            </NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span
              className={`hidden sm:flex items-center gap-1.5 text-xs px-2 py-1 rounded-full border ${health.data?.llm_mode === 'llm' ? 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300' : 'border-amber-400/30 bg-amber-400/10 text-amber-300'}`}
            >
              <Radio size={12} />{' '}
              {health.data ? (health.data.llm_mode === 'llm' ? 'LLM agents live' : 'Offline agents') : 'connecting…'}
            </span>
            <select
              value={i18n.language}
              onChange={(e) => setLang(e.target.value)}
              className="bg-panel border border-line rounded-lg text-sm px-2 py-1"
              aria-label="Language"
            >
              <option value="en">English</option>
              <option value="hi">हिन्दी</option>
              <option value="ta">தமிழ்</option>
            </select>
            <NavLink
              to="/judge"
              className={({ isActive }) =>
                `flex items-center gap-1.5 text-sm font-semibold px-3 py-1.5 rounded-lg border ${isActive ? 'btn-primary' : 'btn-primary'}`
              }
            >
              <Gavel size={15} /> {t('judgeMode')}
            </NavLink>
          </div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="flex-1 outline-none">
        <Suspense
          fallback={
            <p role="status" aria-live="polite" className="p-8 text-center text-sm text-slate-500">
              Loading…
            </p>
          }
        >
          <Routes>
            <Route path="/" element={<Chat />} />
            <Route path="/tour" element={<Road />} />
            <Route path="/time-machine" element={<TimeMachine />} />
            <Route path="/know-yourself" element={<KnowYourself />} />
            <Route path="/desk" element={<Desk />} />
            <Route path="/desk/:symbol" element={<Desk />} />
            <Route path="/noise" element={<NoiseFilter />} />
            <Route path="/portfolio" element={<Portfolio />} />
            <Route path="/judge" element={<Judge />} />
            <Route path="/graph" element={<Graph />} />
            <Route path="/memo/:runId" element={<MemoPage />} />
          </Routes>
        </Suspense>
      </main>

      <footer className="border-t border-line/80 text-center text-xs text-slate-500 py-3 px-4">
        ⚠ {t('disclosure')}
      </footer>
    </div>
  )
}
