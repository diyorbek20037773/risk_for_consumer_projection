---
name: dashboard-ui
description: Design rules for the TenderScan AI dashboard — neutral background, single accent colour, risk-level colours, big numbers, projector-readable typography, layout per page and an Uzbek UI glossary. Use whenever building or changing anything in web/.
---
# Dashboard UI rules

## Visual system
- Neutral background (`#F7F8FA` light / `#0F1115` dark), surfaces white / `#171A21`, 1px borders `#E3E6EB` / `#2A2F3A`. No gradients, no glassmorphism.
- One accent colour: `#1F5FD1` (links, primary buttons, selected states).
- Risk colours (only for risk), **binary**: green `#2E9E5B` "Yashil", red `#D64545` "Qizil — tekshiruvga tavsiya etiladi". No yellow. Always pair colour with the text label — colour-blind safe. Show the 0–100 score next to the badge.
- Font: Inter (fallback system-ui). Base 16px; KPI numbers 40–48px semibold, tabular-nums. Max 2 weights per screen.
- Spacing on 4/8 px grid. Content max width 1280px. Must read on a projector at 1280×720 and on a 375px phone (tables become cards).
- Numbers: thousands separator space (`1 234 567`), amounts in "mln so'm" / "mlrd so'm", percentages 0 decimals unless < 10%.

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
