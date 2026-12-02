---
name: legal-guardrails
description: Legal and ethical guardrails for Risk — "signal, not accusation" wording, pseudonymization of individual entrepreneurs (YTT) data, source attribution for every fact. Use whenever writing UI copy, explanations, reports, pitch text, or exposing company/person data.
---
# Legal & ethical guardrails

## 1. Signal, not accusation
- Allowed: "xavf signali", "shubhali naqsh", "tekshiruvga tavsiya etiladi", "qo'shimcha o'rganish talab etiladi".
- Forbidden about any specific entity: "qonunbuzarlik aniqlandi", "kartel", "jinoyat", "firibgar", "aybdor", "til biriktirgan".
- Every lot card, PDF and export ends with the disclaimer:
  > "Ushbu natija avtomatik skrining asosida olingan xavf signali bo'lib, qonunbuzarlik faktini tasdiqlamaydi. Yakuniy xulosa vakolatli organ tomonidan tekshiruv natijasida chiqariladi."
- In the demo, never call a real company a cartel; synthetic/injected examples may be labelled "sintetik stsenariy".

### PU learning / AI pattern score framing (team decision 2026-12-02)
- The PU model answers **"who should be checked first?"** — never **"who is guilty?"**.
- Show it only as a review-priority rank ("Birinchi navbatda tekshirish: eng yuqori X%"), never as a probability, percentage of guilt, or label. It never sets qizil/yashil on its own.
- Pitch wording: "AI xodimlarning cheklangan vaqtini eng ko'p foyda beradigan lotlarga yo'naltiradi".

## 2. Personal data (YTT / individuals)
- Individual entrepreneurs' names and 14-digit PINFL are personal data.
- Detection: legal form contains "YTT", "yakka tartibdagi tadbirkor", "ИП", or identifier length == 14, or name looks like a person (F.I.O. pattern).
- Mask mode (`?mask=1`, UI toggle "Niqoblash"): replace name with `YTT-<6 hex of sha256(salt+id)>`, identifier with same alias. Deterministic so graph links still work. Salt from env var `MASK_SALT` (in `.env`, never committed).
- Default for demo/presentation: mask ON for YTT; legal entities shown.
- Do not store any data beyond what is publicly published.

## 3. Sources
- Every number in UI copy, pitch, README or docs either comes from our computed data (cite the script/query) or from `docs/sources.md` (title, outlet, date, URL, accessed date).
- Unknown → write `[TODO: source]`; never invent.

## 4. Scraping ethics
- Public pages only, polite rate (see `uzex-data`), identified User-Agent, cache to minimise load.
