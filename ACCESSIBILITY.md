# Accessibility

FlashCash is built for first-time investors, including people who are more comfortable in Hindi or Tamil than in English, people who use a keyboard or a screen reader, and people who find dense financial text hard to read. We target **WCAG 2.2 level AA**.

## What the app does

| Need | What FlashCash does | Where |
|---|---|---|
| **Language** | The interface is available in English, हिन्दी (Hindi) and தமிழ் (Tamil), switchable at any time from the header. Analyses are explained in the selected language. `<html lang>` follows the selected language, so screen readers use the right pronunciation (WCAG 3.1.1). | `frontend/src/locales.ts`, `frontend/src/i18n.ts` |
| **Listening instead of reading** | **Read to me / Listen** buttons read the headline and summary aloud with the browser's own speech engine, using an Indian voice for the selected language (`en-IN`, `hi-IN`, `ta-IN`). No audio leaves the device. | `speak()` in `frontend/src/i18n.ts` |
| **Plain language** | Every analysis opens with a one-sentence headline and a 4–6 sentence summary written for a first-time investor. Technical terms carry glossary tooltips. Probabilities are shown as natural frequencies ("62 out of 100"), which research shows people read more accurately than percentages. | `IconArray.tsx`, `Desk.tsx`, `KeyMetricsExplained.tsx` |
| **Keyboard use** | A **Skip to content** link is the first focusable element. All controls are native buttons, links, inputs and selects, so they work with Tab, Enter and Space. A high-contrast focus ring (`:focus-visible`) is always shown on the focused element. | `App.tsx`, `index.css` |
| **Screen readers** | Landmarks (`banner`, a `nav` labelled "Main", `main`, `contentinfo`). Every form control has an accessible name (`aria-label`), toggles expose `aria-pressed`, and progress messages ("thinking…", page loading) are announced through `role="status"` live regions. | `App.tsx`, `pages/*.tsx` |
| **Charts** | Charts carry text alternatives: the icon array announces "N out of 100", the evidence compass announces its direction, evidence strength and probability, and the factor radar reads out every pillar score. Each compass segment has a tooltip with its score. | `IconArray.tsx`, `Compass.tsx`, `FactorRadar.tsx` |
| **Colour and contrast** | Body text is deep green on white (about 14.6:1). Secondary text and accent text use shades chosen to meet the 4.5:1 AA ratio on white. Meaning is never carried by colour alone: stances, verdicts and statuses are written out ("leans bullish", "quarantined", "blocked"). | `index.css` |
| **Motion** | With the operating system's **reduce motion** setting on, animations and transitions are effectively switched off. | `index.css` (`prefers-reduced-motion`) |
| **Cognitive load** | One idea per screen. The guided **Investing Road** walks a beginner through eleven short stations, and progress is saved so they can stop and come back. | `pages/Road.tsx`, `progress.ts` |
| **Printing** | Research memos save as a clean A4 PDF: app chrome hidden, no split tables or cards, page numbers and the disclaimer on every page, and charts that carry direction and values as text, not colour alone. | `components/chat/memo.css` (`@page`, `@media print`) |

## How we check it

- `frontend/src/locales.test.ts` fails the build if any language is missing a string, has an empty string, or was left untranslated.
- `frontend/src/format.test.ts` checks the read-aloud voice for each language.
- Colour pairs were measured against the WCAG contrast formula when the palette was chosen.
- Manual checks: keyboard-only navigation through every page, and the browser's accessibility tree for names and roles.

## Feedback

If something is hard to use, please open an issue describing the page, the assistive technology you use and what happened.
