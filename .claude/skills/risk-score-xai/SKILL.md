---
name: risk-score-xai
description: How Risk computes and calibrates the 0–100 risk score (rules + IsolationForest + weak-label LightGBM), risk level bands, and templates that turn SHAP/rule contributions into one-sentence Uzbek explanations. Use when touching scoring, explanations or any user-facing "why is this risky" text.
---
# Risk score & XAI

## Score composition
```
rule_score   = Σ w_k · flag_k            (normalised to 0–1; weights in ml/config.yaml)
anomaly      = IsolationForest score → rank-percentile 0–1
model_prob   = LightGBM trained on weak labels → 0–1
risk_raw     = 0.4·rule_score + 0.3·model_prob + 0.3·anomaly
risk         = round(100 · percentile_rank(risk_raw))   # 0–100, interpretable as "riskier than X% of lots"
```
Weak labels: positive = ≥ 2 strong red flags (e.g. single bidder + price_drop < 1% + top-supplier share > 0.7 at that customer); negative = ≥ 4 bidders + price_drop > 10%; others unlabeled (excluded from training). Exclude the flag features themselves from the LightGBM input or report it honestly (avoid pure label leakage → use correlated but not identical features).

## Levels (UI)
| Level | Range | Uzbek | Colour token |
|---|---|---|---|
| green | < 2 point-carrying indicators, or outside the daily queue | yashil (past xavf) | `risk-low` |
| red | ≥ 2 point-carrying indicators AND fits the daily capacity queue (10 × 8) | qizil (tekshiruvga tavsiya etiladi) | `risk-high` |

Binary output decided by the team on 2026-12-02 (no yellow). The threshold and the red share are NOT preset: they come from the selected model's test-set metrics (docs/model_plan.md). Current rule (user decision 2026-12-02, `ml/engine_v2.py`): 100-point indicator system, points = 100·w/Σw from data-driven weights; qizil = ≥ 2 point-carrying indicators AND the lot fits the daily capacity queue (10 inspectors × 8 lots). No fixed score threshold. Indicators with 0 points are shown as reasons marked "kuzatuvda".

## Explanations
For each lot: SHAP values (TreeExplainer on LightGBM) + active rule flags → rank by contribution → top 3 → template.

Templates (fill with formatted numbers, `{x:.0%}` style; amounts in "mln so'm"):
| Signal key | Uzbek sentence template |
|---|---|
| price_drop_low | Shartnoma narxi boshlang'ich narxdan atigi {drop:.1%} ga pasaygan — raqobat sezilmaydi. |
| single_bidder | Savdoda faqat {n} ta ishtirokchi qatnashgan. |
| customer_top_share | G'olib ushbu buyurtmachining shartnomalarining {share:.0%} ini olgan. |
| customer_hhi | Buyurtmachi bo'yicha yetkazib beruvchilar konsentratsiyasi yuqori (HHI = {hhi:.2f}). |
| pair_jaccard | {a} va {b} {c} ta savdoda birga qatnashgan (o'xshashlik {j:.0%}). |
| never_beat | {loser} {c} marta {winner} bilan birga qatnashgan va har safar {winner} yutgan. |
| rotation | {k} ta kompaniya guruhida g'oliblar navbatma-navbat almashgan (rotatsiya indeksi {r:.2f}). |
| market_split | Guruh a'zolari har biri o'z hududida/buyurtmachisida yutadi ({detail}). |
| cover_bid | Yutqazgan takliflar g'olibdan bir xil oraliqda qimmatroq (CV = {cv:.3f}). |
| name_similar | Ishtirokchilar nomlari juda o'xshash: "{a}" va "{b}". |
| anomaly | Savdo parametrlari umumiy naqshdan keskin farq qiladi (anomaliya balli {p:.0%}). |

Closing line always: **"Xulosa: tekshiruvga tavsiya etiladi. Bu ayblov emas, balki xavf signali."**

Rules: numbers must come from data; never use words "kartel", "jinoyat", "qonunbuzarlik aniqlandi" about a specific entity. Respect mask mode when names are inserted.
