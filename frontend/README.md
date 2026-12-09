# FlashCash web app

React 19 + TypeScript + Vite + Tailwind CSS v4. It talks to the FastAPI backend over REST and Server-Sent Events (`/api/*`, proxied to `http://127.0.0.1:8000` in development). Project overview: [../README.md](../README.md).

## Scripts

| Command         | What it does                                                                   |
| --------------- | ------------------------------------------------------------------------------ |
| `npm run dev`   | Dev server on http://localhost:5173 with the API proxy                         |
| `npm run lint`  | oxlint (React hooks rules, TypeScript, correctness)                            |
| `npm test`      | vitest unit tests (translations, formatting, read-aloud voice, saved progress) |
| `npm run build` | Strict TypeScript check, then the production build in `dist/`                  |

## Pages

| Route            | Page           | Purpose                                                                |
| ---------------- | -------------- | ---------------------------------------------------------------------- |
| `/`              | `Chat`         | Chat front door: analyse, paste news, ask, compare, portfolio, what-if |
| `/tour`          | `Road`         | The Investing Road: eleven guided stations for first-time investors    |
| `/desk/:symbol`  | `Desk`         | Company desk: story, 10-pillar radar, live research and forecast       |
| `/judge`         | `Judge`        | Judge Mode: add a feed item and re-run affected stocks live            |
| `/graph`         | `Graph`        | Knowledge graph: ownership, insiders, sectors, macro exposure, paths   |
| `/portfolio`     | `Portfolio`    | Risk-managed paper portfolio and stress tests                          |
| `/noise`         | `NoiseFilter`  | Spot-the-trap game with fictional companies                            |
| `/time-machine`  | `TimeMachine`  | ₹ grown in NIFTY vs gold vs a fixed deposit                            |
| `/know-yourself` | `KnowYourself` | Risk-profile quiz that tightens portfolio limits                       |
| `/memo/:runId`   | `MemoPage`     | Printable institutional-style research memo                            |

The chat home loads first; every other page is code-split with `React.lazy` and fetched on first visit.

## Structure

```
src/
  App.tsx            layout, header, language switcher, routes (lazy-loaded)
  api.ts             fetch client and SSE stream helper, ₹ and % formatters
  i18n.ts            i18next setup, <html lang> sync, read-aloud (Web Speech API)
  locales.ts         English, Hindi and Tamil strings
  progress.ts        journey progress and risk profile (localStorage)
  pages/             one file per route
  components/        forecast panel, icon array, compass, radar, debate arena, citations
  components/chat/   live analysis, research theatre, memo, company story
  test/setup.ts      in-memory localStorage for unit tests
```

## Accessibility

Skip link, landmarks, labelled controls, live regions, visible focus, reduced motion, WCAG AA text contrast and chart text alternatives. Details: [../ACCESSIBILITY.md](../ACCESSIBILITY.md).
