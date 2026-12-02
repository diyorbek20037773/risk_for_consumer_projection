---
name: dashboard-ui
description: Design rules for the Risk dashboard — neutral background, single accent colour, risk-level colours, big numbers, projector-readable typography, layout per page and an Uzbek UI glossary. Use whenever building or changing anything in web/.
---
# Dashboard UI rules

## Visual system (government-portal visual language; tokens in `web/src/index.css`)
Adopt the clean, airy, bordered-card look of the public services portal, but **never** its state emblem, logo, name or
slogan: the product is "Risk" and must not look like it *is* a government portal.

| Token | Light (default) | Dark |
|---|---|---|
| background `--color-canvas` | `#F3F4F6` (alt section `#E6EBF2`) | `#0F172A` |
| surface / cards `--color-surface` | `#FFFFFF` | `#1E293B` |
| border `--color-line` / strong | `#E5E7EB` / `#B6BDCC` | `#334155` / `#52627A` |
| text `--color-ink` / body / muted | `#2D2D2D` / `#404040` / `#5A5A5A` | `#F1F5F9` / `#E2E8F0` / `#94A3B8` |
| primary `--color-accent(-solid)` | `#0068E0` (hover `#005BC4`, tint `#0068E01A`) | links `#60A5FA`, solid buttons `#2563EB` (white text passes AA) |
| gold highlight `--color-gold` | `#EBB134` — one key metric only, as an accent bar, never as text | same |
| risk qizil (text / fill / chip bg) | `#B91C1C` / `#EF4444` / `#FEF2F2` | `#FCA5A5` / `#F87171` / 12% tint |
| risk yashil (text / fill / chip bg) | `#007A38` / `#009846` / `#E8F7EE` | `#6EE7B7` / `#34D399` / 12% tint |

- Theme: light by default, dark when the OS prefers dark; the header toggle remembers the choice (`localStorage`, try/catch).
  Components use tokens only (no hex in components); Recharts and the force graph read resolved colours from `useTheme()`.
- Risk colours are **binary** and only for risk: qizil "Tekshiruvga tavsiya etiladi" / yashil. No yellow. Always pair colour
  with the text label and show the 0–100 score next to the badge. Network cluster palettes avoid both risk colours.
- The commission view never shows the overall score/badge (it includes customer–supplier rules); its supplier–supplier
  indicator uses accent tones, not red/green.
- Type: Montserrat 600–800 for headings and figures (`.page-title`, `.figure`), Inter 400–600 for body/UI; base 16px,
  page titles 28–32px/700, card titles 16–18px/600, `tabular-nums` for figures.
- Shape: cards 14px radius (`rounded-lg`), inputs/buttons 10px (`rounded-md`), chips/badges pill. Borders first; soft shadow
  only on hover (`0 4px 16px rgba(15,23,42,.06)`). Focus ring: 2px primary outline + `0 0 0 4px` 35% primary halo.
- Layout: white header bar with a thin bottom border, nav row with a primary-blue underline on the active item, breadcrumb
  row under the header, role badge + language switcher + theme toggle + "Niqoblash" top-right. Overview opens with
  portal-style section cards (icon, title, one-line description, live count).
- Spacing on a 4/8px grid, content max width 1280px on `main` only. Must read on a projector at 1280×720 and on a 375px
  phone with no horizontal scroll (tables become cards); tap targets ≥ 44px.
- Numbers: thousands separator space (`1 234 567`), one decimal separator everywhere (comma), amounts in mln/mlrd with
  the language's unit (so'm / сум / UZS), percentages 0 decimals unless < 10%.

## Languages
Exactly three, switcher in the header: **O'zbekcha (lotin)**, **Русский**, **English**. Uzbek and Russian must be complete
and proofread (World Bank ToR requires uz + ru); English complete. All UI strings live in `web/src/i18n/{uz,ru,en}.ts`
(ru/en are typed against uz, so a missing key fails the build); server texts (explanations, recommendations, PDF labels)
in `api/i18n.py`, selected by `?lang=`.

## Pages
1. **Umumiy ko'rinish** (`/`): 4 KPI tiles (tahlil qilingan savdolar, yuqori xavfli savdolar, xavf ostidagi summa, tarmoq guruhlari) → risk distribution bar chart → by region/customer-type bar chart → top-10 risky lots table.
2. **Xavfli savdolar** (`/lots`): filter bar (xavf darajasi, hudud, buyurtmachi, sana, qidiruv) + table (ball badge, lot, buyurtmachi, g'olib, summa, ishtirokchilar, asosiy signal) + pagination.
3. **Savdo kartochkasi** (`/lots/:id`): big score badge, 3 explanation sentences with icons, bidders table, link to graph, "Qo'mitaga yuborish" button.
4. **Kompaniyalar tarmog'i** (`/graph`): full-height force graph, legend, side panel on click.
5. **Hisobot**: CSV/PDF export.

## Glossary (EN → UZ)
| English | Uzbek |
|---|---|
| Overview | Umumiy ko'rinish |
| Risky lots | Xavfli savdolar |
| Lot card | Savdo kartochkasi |
| Company network | Kompaniyalar tarmog'i |
| Risk score | Xavf balli |
| Risk level green/red | Xavf darajasi: yashil / qizil |
| Recommended for review | Tekshiruvga tavsiya etiladi |
| Why risky? | Nega shubhali? |
| Customer | Buyurtmachi |
| Winner | G'olib |
| Participants | Ishtirokchilar |
| Start price | Boshlang'ich narx |
| Contract price | Shartnoma narxi |
| Price drop | Narx pasayishi |
| Region | Hudud |
| Date | Sana |
| Search | Qidirish |
| Filters | Filtrlar |
| Reset | Tozalash |
| Export CSV / PDF | CSV yuklab olish / PDF yuklab olish |
| Send to committee | Qo'mitaga yuborish |
| Pseudonymize | Niqoblash |
| Loading… | Yuklanmoqda… |
| No data | Ma'lumot topilmadi |
| Error, retry | Xatolik yuz berdi. Qayta urinish |
| Group / community | Guruh |
| Co-bidding | Birga qatnashish |
| Signal | Signal |
| Source | Manba |
