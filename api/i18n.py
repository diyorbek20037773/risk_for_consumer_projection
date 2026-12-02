"""Server-side texts in uz / ru / en (explanations, recommendations, flags, PDF labels).

Wording rule in every language: a risk signal, never an accusation.
"""
from __future__ import annotations

import re
from typing import Any

LANGS = ("uz", "ru", "en")


def norm_lang(lang: str | None) -> str:
    return lang if lang in LANGS else "uz"


def dec(x: float, nd: int = 1) -> str:
    """Decimal with a comma separator (one separator everywhere)."""
    return f"{x:.{nd}f}".replace(".", ",")


def pct(x: float, nd: int = 1) -> str:
    return f"{dec(100 * x, nd)}%"


T: dict[str, dict[str, Any]] = {
    "uz": {
        "disclaimer": "Ushbu natija avtomatik skrining asosida olingan xavf signali bo'lib, qonunbuzarlik faktini "
                      "tasdiqlamaydi. Yakuniy xulosa vakolatli organ tomonidan tekshiruv natijasida chiqariladi.",
        "closing": "Xulosa: tekshiruvga tavsiya etiladi. Bu ayblov emas, balki xavf signali.",
        "sources": "Manba: etender.uzex.uz, xarid.icppa.uz",
        "no_protocol": "Bayonnoma ma'lumoti yo'q",
        "level": {"qizil": "Qizil — tekshiruvga tavsiya etiladi", "yashil": "Yashil — sezilarli xavf signali yo'q"},
        "verdict_red": lambda k, n, thr=70: f"Qizil: {n} ta qoidadan {k} tasi ishga tushdi (ball ≥ {thr})",
        "verdict_green": lambda k, n: f"Yashil: {n} ta qoidadan {k} tasi ishga tushdi",
        "rules": {
            "low_comp_no_drop": ("Kam raqobat va narx deyarli tushmagan", "Ishtirokchilar 2 tadan ko'p emas va narx pasayishi 1% dan kam."),
            "captive_customer": ("Buyurtmachida doimiy g'olib", "G'olib shu buyurtmachining oldingi savdolarining kamida yarmini yutgan (kamida 10 ta savdo)."),
            "winner_never_discounts": ("G'olib narxni tushirmaydi", "G'olib oldingi g'alabalarining kamida 80% ida narxni deyarli tushirmagan."),
            "single_bidder": ("Yagona ishtirokchi", "Savdoda faqat bitta ishtirokchi qatnashgan."),
            "repeat_pair": ("Takroriy juftlik", "G'olib shu buyurtmachida bundan oldin kamida 5 marta yutgan."),
            "drop_below_expected": ("Narx pasayishi kutilganidan past", "Narx pasayishi shu raqobat darajasi uchun odatdagidan ancha past (eng past 10%)."),
        },
        "features": {
            "price_drop": "narx pasayishi", "drop_vs_expected": "kutilgan narx pasayishidan farq", "n_participants": "ishtirokchilar soni",
            "log_start": "lot summasi", "is_budget": "buyurtmachi turi", "log_cust_prior_lots": "buyurtmachining savdolar soni",
            "cust_prior_single_rate": "buyurtmachida yagona ishtirokchili savdolar ulushi", "cust_prior_lowcomp_rate": "buyurtmachida kam raqobatli savdolar ulushi",
            "cust_prior_lowdrop_rate": "buyurtmachida narx tushmagan savdolar ulushi", "winner_share_at_customer": "g'olibning shu buyurtmachidagi ulushi",
            "log_pair_prior_wins": "g'olib–buyurtmachi takroriy g'alabalari", "log_winner_prior_wins": "g'olibning g'alabalari soni",
            "winner_prior_lowdrop_rate": "g'olib narxni tushirmagan g'alabalar ulushi", "log_winner_prior_customers": "g'olibning buyurtmachilari soni",
        },
        "reason": {
            "low_comp_no_drop": lambda p: (f"Savdoda yagona ishtirokchi qatnashgan va narx atigi {pct(p['drop'])} ga tushgan." if p["n"] == 1
                                           else f"Savdoda {p['n']} ta ishtirokchi qatnashgan va narx atigi {pct(p['drop'])} ga tushgan."),
            "captive_customer": lambda p: f"G'olib shu buyurtmachining oldingi {p['cust_lots']} ta savdosining {pct(p['share'], 0)} ini yutgan.",
            "winner_never_discounts": lambda p: f"G'olib oldingi {p['wins']} ta g'alabasining {pct(p['lowdrop'], 0)} ida narxni deyarli tushirmagan.",
            "single_bidder": lambda p: "Savdoda yagona ishtirokchi qatnashgan.",
            "repeat_pair": lambda p: f"G'olib shu buyurtmachida bundan oldin {p['pair']} marta yutgan.",
            "drop_below_expected": lambda p: f"Narx pasayishi ({pct(p['drop'])}) shu raqobat darajasi uchun odatdagidan ({pct(p['expected'])}) ancha past.",
            "anomaly": lambda p: f"Savdo parametrlari umumiy naqshdan keskin farq qiladi (asosiy omil: {p['feature']}).",
            "weak": lambda p: "Bir nechta kuchsiz signal birgalikda.",
            "perennial_runner_up": lambda p: "Ishtirokchilardan biri oldingi savdolarda bir necha bor zaxira g'olib bo'lgan, lekin hech yutmagan.",
            "commission_concentration": lambda p: "Shu tarkibdagi komissiyaning oldingi savdolarining ko'pini bir xil firma yutgan.",
            "decorative_bidder": lambda p: "Yutqazgan ishtirokchi oldingi savdolarda ham doim boshlang'ich narxga teng taklif bergan.",
            "cover_pair": lambda p: "G'olib va 2-o'rindagi firma oldin ham birga qatnashgan; har safar o'sha firma yutgan, ikkinchisi biroz qimmatroq taklif bergan.",
            "handoff_repeat": lambda p: "G'alabalar bir xil firmalar o'rtasida takroran almashib turadi.",
            "fast_submissions": lambda p: "Ishtirokchilarning takliflari 10 daqiqadan kam farq bilan yuborilgan.",
            "vat_anomaly": lambda p: "Taklifda QQS bo'yicha anomaliya bor.",
            "subjective_decides": lambda p: "G'olibni ekspert (subyektiv) bali hal qilgan.",
        },
        "hint": {
            "never_beat": lambda p: f"G'olib bilan {p['c']} ta savdoda birga qatnashgan va har safar g'olib yutgan.",
            "always_second": lambda p: f"Doim 2-o'rinda: {p['nb']} ta savdodan {p['n2']} tasida.",
            "never_won": lambda p: f"{p['nb']} ta savdoda qatnashgan, birortasida yutmagan.",
            "time_gap": lambda p: f"Taklif {p['other']} taklifidan {p['mins']} daqiqa farq bilan yuborilgan.",
            "same_tech": lambda p: f"Texnik ball {p['other']} bilan bir xil ({p['score']}).",
            "red_wins": lambda p: f"G'olib sifatida {p['red']} ta qizil savdo (jami {p['total']} ta g'alaba).",
        },
        "rec": {
            "green": "Baholash natijasini tasdiqlash mumkin. Sezilarli xavf signali yo'q.",
            "green_watch": "Daraja yashil. Quyidagi sabablar faqat e'tibor uchun ko'rsatiladi, harakat talab qilinmaydi.",
            "red": "Shartnoma imzolanishidan oldin qo'shimcha tekshiruv tavsiya etiladi (risk bo'limiga yuborish).",
            "no_competition": "Haqiqiy raqobat bo'lmagan bo'lishi mumkin. Savdoni risk bo'limiga yuborish yoki qayta e'lon qilish tavsiya etiladi.",
            "ss_strong": "Ishtirokchilar o'rtasida bir nechta xavf belgisi bor. Raqobat qo'mitasiga murojaat qilish tavsiya etiladi.",
            "ss_some": "Ishtirokchilar o'rtasida xavf belgisi bor. Qo'shimcha o'rganish tavsiya etiladi.",
            "ss_none": "Ishtirokchilar o'rtasida sezilarli xavf belgisi yo'q.",
            "ss_noprot": "Bayonnoma ma'lumoti yo'q: ishtirokchilar o'rtasidagi belgilarni baholab bo'lmaydi.",
        },
        "ss_flags": {
            "perennial_runner_up": "Doimiy 2-o'rindagi ishtirokchi",
            "filler_bidder": "Doim yutqazadigan (to'ldiruvchi) ishtirokchi",
            "loser_at_start": "Yutqazgan taklif boshlang'ich narxga juda yaqin (≥ 99%)",
            "fast_submissions": "Takliflar orasidagi farq 10 daqiqadan kam",
            "cover_pair": "Soxta taklif juftligi (narxlar doimiy oraliqda)",
            "same_tech": "Ishtirokchilarning texnik ballari bir xil",
            "decorative_bidder": "Yutqazgan ishtirokchi doim boshlang'ich narxga teng taklif beradi",
            "handoff_repeat": "G'alabalar bir xil firmalar o'rtasida almashadi",
        },
        "ss_level": {"strong": "Kuchli", "some": "Bor", "none": "Yo'q", "noprot": "Bayonnoma ma'lumoti yo'q"},
        "statuses": {"yangi": "Yangi", "korib_chiqilmoqda": "Ko'rib chiqilmoqda", "asossiz": "Asossiz",
                     "ogohlantirish": "Buyurtmachiga ogohlantirish", "toxtatish": "Shartnomani to'xtatib turish tavsiyasi"},
        "routing": {"supplier_supplier": ("Ishtirokchilar o'rtasida", "Buyurtmachi komissiyasiga ham ko'rsatiladi"),
                    "customer_supplier": ("Buyurtmachi–ishtirokchi", "Faqat Qo'mita uchun")},
        "commission_actions": {"explain": "Ishtirokchilardan tushuntirish so'raldi", "refer": "Raqobat qo'mitasiga murojaat yuborildi",
                               "no_risk": "Xavf yo'q deb belgilandi"},
        "audit": {
            "status": lambda p: f"Holat: {p['from']} → {p['to']}", "assign": lambda p: f"Biriktirildi: {p['to']}",
            "unassign": lambda p: "Biriktirish bekor qilindi", "urgent_on": lambda p: "Shoshilinch xarid belgilandi",
            "urgent_off": lambda p: "Shoshilinch xarid belgisi olib tashlandi", "comment": lambda p: "Izoh yangilandi",
            "reason": lambda p: f"Sabab: {p['text']}",
            "settings": lambda p: "Sig'im sozlamalari o'zgartirildi (" + "; ".join(p["changes"]) + ")",
            "commission": lambda p: p["label"] + (f": {p['comment']}" if p.get("comment") else ""),
        },
        "errors": {
            "actor": "Noma'lum xodim. Rolni tanlang.", "status": "Noma'lum holat.",
            "urgent_stop": "Shoshilinch xarid uchun faqat ogohlantirish beriladi, to'xtatish tavsiyasi berilmaydi.",
            "assignee": "Inspektor raqami xodimlar sonidan oshmasligi kerak.", "action": "Noma'lum amal.",
            "no_risk_comment": "Xavf yo'q deb belgilash uchun izoh yozing.", "reason": "Qaror uchun sabab yozing.",
        },
        "pdf": {
            "title_committee": "Raqobat qo'mitasi uchun risk xulosasi", "title_commission": "Buyurtmachi komissiyasi uchun risk xulosasi",
            "lot": "Lot №", "made": "Tuzilgan", "subject": "Savdo predmeti", "customer": "Buyurtmachi", "winner": "G'olib",
            "date": "Bayonnoma sanasi", "start": "Boshlang'ich narx", "contract": "Shartnoma narxi", "drop": "Narx pasayishi",
            "n": "Ishtirokchilar soni", "eval": "Baholash usuli", "min_score": "minimal ball", "commission_size": "Komissiya a'zolari soni",
            "level_red": lambda s: f"LOT XAVF DARAJASI: QIZIL ({s}/100) — tekshiruvga tavsiya etiladi",
            "level_green": lambda s: f"LOT XAVF DARAJASI: YASHIL ({s}/100) — sezilarli xavf signali yo'q",
            "ss_indicator": "ISHTIROKCHILAR O'RTASIDAGI SIGNAL", "compare": "ISHTIROKCHILARNI SOLISHTIRISH",
            "cols": ["O'rin", "Ishtirokchi", "Narx (QQS bilan)", "Narx farqi", "Tex. ball", "Yakuniy", "Holat", "Signallar"],
            "st_disq": "Malakadan o'tmagan", "st_win": "G'olib", "st_res": "Zaxira g'olib", "st_ok": "Muvofiq",
            "winner_lot_signal": "Lot signallari g'olibga tegishli",
            "dot_note": "● — ishtirokchi bo'yicha bayonnomalar tarixidan xavf belgisi mavjud.",
            "no_protocol": "Bayonnoma ma'lumoti hali yuklanmagan. Solishtirish jadvali bayonnoma yuklangandan keyin paydo bo'ladi.",
            "why": "NEGA SHUBHALI (asosiy sabablar)", "none": "Sezilarli xavf signali yo'q.", "fired": "Ishga tushgan qoidalar",
            "anomaly": "Anomaliya modeli bo'yicha asosiy omil", "rec": "TAVSIYA", "lot_page": "Lot sahifasi", "checks": "TEKSHIRISH RO'YXATI",
            "footer": "Xavf signali, ayblov emas", "page": lambda n: f"{n}-sahifa",
        },
    },
    "ru": {
        "disclaimer": "Данный результат является сигналом риска, полученным в ходе автоматического скрининга, и не подтверждает "
                      "факт правонарушения. Окончательное заключение выносит уполномоченный орган по итогам проверки.",
        "closing": "Вывод: рекомендуется к проверке. Это не обвинение, а сигнал риска.",
        "sources": "Источник: etender.uzex.uz, xarid.icppa.uz",
        "no_protocol": "Нет данных протокола",
        "level": {"qizil": "Красный — рекомендуется к проверке", "yashil": "Зелёный — значимых сигналов риска нет"},
        "verdict_red": lambda k, n, thr=70: f"Красный: сработало правил {k} из {n} (балл ≥ {thr})",
        "verdict_green": lambda k, n: f"Зелёный: сработало правил {k} из {n}",
        "rules": {
            "low_comp_no_drop": ("Низкая конкуренция без снижения цены", "Участников не больше двух, снижение цены менее 1%."),
            "captive_customer": ("Постоянный победитель у заказчика", "Победитель выиграл не менее половины прошлых лотов этого заказчика (не менее 10 лотов)."),
            "winner_never_discounts": ("Победитель не снижает цену", "Не менее чем в 80% прошлых побед победитель почти не снижал цену."),
            "single_bidder": ("Единственный участник", "В торгах участвовал только один участник."),
            "repeat_pair": ("Повторяющаяся пара", "Победитель уже выигрывал у этого заказчика не менее 5 раз."),
            "drop_below_expected": ("Снижение цены ниже ожидаемого", "Снижение цены значительно ниже обычного для такого уровня конкуренции (нижние 10%)."),
        },
        "features": {
            "price_drop": "снижение цены", "drop_vs_expected": "отклонение от ожидаемого снижения", "n_participants": "число участников",
            "log_start": "сумма лота", "is_budget": "тип заказчика", "log_cust_prior_lots": "число лотов заказчика",
            "cust_prior_single_rate": "доля лотов заказчика с одним участником", "cust_prior_lowcomp_rate": "доля лотов заказчика с низкой конкуренцией",
            "cust_prior_lowdrop_rate": "доля лотов заказчика без снижения цены", "winner_share_at_customer": "доля победителя у этого заказчика",
            "log_pair_prior_wins": "повторные победы пары победитель–заказчик", "log_winner_prior_wins": "число побед победителя",
            "winner_prior_lowdrop_rate": "доля побед без снижения цены", "log_winner_prior_customers": "число заказчиков победителя",
        },
        "reason": {
            "low_comp_no_drop": lambda p: (f"В торгах участвовал один участник, цена снизилась всего на {pct(p['drop'])}." if p["n"] == 1
                                           else f"В торгах участвовали {p['n']} участника(-ов), цена снизилась всего на {pct(p['drop'])}."),
            "captive_customer": lambda p: f"Победитель выиграл {pct(p['share'], 0)} из {p['cust_lots']} прошлых лотов этого заказчика.",
            "winner_never_discounts": lambda p: f"В {pct(p['lowdrop'], 0)} из {p['wins']} прошлых побед победитель почти не снижал цену.",
            "single_bidder": lambda p: "В торгах участвовал единственный участник.",
            "repeat_pair": lambda p: f"Победитель ранее уже выигрывал у этого заказчика {p['pair']} раз.",
            "drop_below_expected": lambda p: f"Снижение цены ({pct(p['drop'])}) значительно ниже обычного для такого уровня конкуренции ({pct(p['expected'])}).",
            "anomaly": lambda p: f"Параметры торгов резко отличаются от общей картины (главный фактор: {p['feature']}).",
            "weak": lambda p: "Несколько слабых сигналов одновременно.",
            "perennial_runner_up": lambda p: "Один из участников неоднократно был резервным победителем в прошлых торгах, но ни разу не выиграл.",
            "commission_concentration": lambda p: "Большинство прошлых лотов комиссии этого состава выиграла одна и та же фирма.",
            "decorative_bidder": lambda p: "Проигравший участник и в прошлых торгах всегда подавал предложение, равное стартовой цене.",
            "cover_pair": lambda p: "Победитель и участник на 2-м месте и раньше участвовали вместе; каждый раз побеждала та же фирма, а вторая предлагала немного более высокую цену.",
            "handoff_repeat": lambda p: "Победы повторно переходят между одними и теми же фирмами.",
            "fast_submissions": lambda p: "Предложения участников поданы с разницей менее 10 минут.",
            "vat_anomaly": lambda p: "В предложении обнаружена аномалия по НДС.",
            "subjective_decides": lambda p: "Победителя определил экспертный (субъективный) балл.",
        },
        "hint": {
            "never_beat": lambda p: f"Участвовал вместе с победителем в {p['c']} торгах, и каждый раз побеждал победитель.",
            "always_second": lambda p: f"Постоянно на 2-м месте: в {p['n2']} из {p['nb']} торгов.",
            "never_won": lambda p: f"Участвовал в {p['nb']} торгах и ни разу не победил.",
            "time_gap": lambda p: f"Предложение подано с разницей {p['mins']} мин. с предложением {p['other']}.",
            "same_tech": lambda p: f"Технический балл совпадает с {p['other']} ({p['score']}).",
            "red_wins": lambda p: f"Как победитель: красных лотов {p['red']} (всего побед {p['total']}).",
        },
        "rec": {
            "green": "Результат оценки можно утвердить. Значимых сигналов риска нет.",
            "green_watch": "Уровень зелёный. Причины ниже приведены только для сведения, действий не требуется.",
            "red": "До подписания договора рекомендуется дополнительная проверка (направить в отдел рисков).",
            "no_competition": "Реальной конкуренции могло не быть. Рекомендуется направить торги в отдел рисков или объявить их повторно.",
            "ss_strong": "Между участниками есть несколько признаков риска. Рекомендуется обратиться в Комитет по конкуренции.",
            "ss_some": "Между участниками есть признак риска. Рекомендуется дополнительное изучение.",
            "ss_none": "Значимых признаков риска между участниками нет.",
            "ss_noprot": "Нет данных протокола: признаки между участниками оценить невозможно.",
        },
        "ss_flags": {
            "perennial_runner_up": "Участник постоянно на 2-м месте",
            "filler_bidder": "Участник, который всегда проигрывает (заполнитель)",
            "loser_at_start": "Проигравшее предложение почти равно стартовой цене (≥ 99%)",
            "fast_submissions": "Разница между предложениями менее 10 минут",
            "cover_pair": "Пара прикрывающих предложений (цены в постоянном интервале)",
            "same_tech": "Одинаковые технические баллы у участников",
            "decorative_bidder": "Проигравший участник всегда предлагает стартовую цену",
            "handoff_repeat": "Победы переходят между одними и теми же фирмами",
        },
        "ss_level": {"strong": "Сильный", "some": "Есть", "none": "Нет", "noprot": "Нет данных протокола"},
        "statuses": {"yangi": "Новый", "korib_chiqilmoqda": "На рассмотрении", "asossiz": "Необоснованно",
                     "ogohlantirish": "Предупреждение заказчику", "toxtatish": "Рекомендация приостановить договор"},
        "routing": {"supplier_supplier": ("Между участниками", "Показывается и комиссии заказчика"),
                    "customer_supplier": ("Заказчик–участник", "Только для Комитета")},
        "commission_actions": {"explain": "Запрошены пояснения у участников", "refer": "Направлено обращение в Комитет по конкуренции",
                               "no_risk": "Отмечено «риска нет»"},
        "audit": {
            "status": lambda p: f"Статус: {p['from']} → {p['to']}", "assign": lambda p: f"Назначен: {p['to']}",
            "unassign": lambda p: "Назначение снято", "urgent_on": lambda p: "Отмечена срочная закупка",
            "urgent_off": lambda p: "Отметка срочной закупки снята", "comment": lambda p: "Комментарий обновлён",
            "reason": lambda p: f"Причина: {p['text']}",
            "settings": lambda p: "Изменены настройки мощности (" + "; ".join(p["changes"]) + ")",
            "commission": lambda p: p["label"] + (f": {p['comment']}" if p.get("comment") else ""),
        },
        "errors": {
            "actor": "Неизвестный сотрудник. Выберите роль.", "status": "Неизвестный статус.",
            "urgent_stop": "Для срочной закупки допускается только предупреждение, без рекомендации о приостановке.",
            "assignee": "Номер инспектора не может превышать число сотрудников.", "action": "Неизвестное действие.",
            "no_risk_comment": "Для отметки «риска нет» напишите комментарий.", "reason": "Укажите причину решения.",
        },
        "pdf": {
            "title_committee": "Заключение о рисках для Комитета по конкуренции", "title_commission": "Заключение о рисках для комиссии заказчика",
            "lot": "Лот №", "made": "Составлено", "subject": "Предмет закупки", "customer": "Заказчик", "winner": "Победитель",
            "date": "Дата протокола", "start": "Стартовая цена", "contract": "Сумма договора", "drop": "Снижение цены",
            "n": "Число участников", "eval": "Метод оценки", "min_score": "минимальный балл", "commission_size": "Число членов комиссии",
            "level_red": lambda s: f"УРОВЕНЬ РИСКА ЛОТА: КРАСНЫЙ ({s}/100) — рекомендуется к проверке",
            "level_green": lambda s: f"УРОВЕНЬ РИСКА ЛОТА: ЗЕЛЁНЫЙ ({s}/100) — значимых сигналов риска нет",
            "ss_indicator": "СИГНАЛ МЕЖДУ УЧАСТНИКАМИ", "compare": "СРАВНЕНИЕ УЧАСТНИКОВ",
            "cols": ["Место", "Участник", "Цена (с НДС)", "Разница", "Тех. балл", "Итог", "Статус", "Сигналы"],
            "st_disq": "Не прошёл квалификацию", "st_win": "Победитель", "st_res": "Резервный победитель", "st_ok": "Соответствует",
            "winner_lot_signal": "Сигналы лота относятся к победителю",
            "dot_note": "● — по истории протоколов у участника есть признак риска.",
            "no_protocol": "Данные протокола ещё не загружены. Таблица сравнения появится после загрузки протокола.",
            "why": "ПОЧЕМУ ЭТО ПОДОЗРИТЕЛЬНО (основные причины)", "none": "Значимых сигналов риска нет.", "fired": "Сработавшие правила",
            "anomaly": "Главный фактор по модели аномалий", "rec": "РЕКОМЕНДАЦИЯ", "lot_page": "Страница лота", "checks": "СПИСОК ПРОВЕРОК",
            "footer": "Сигнал риска, а не обвинение", "page": lambda n: f"стр. {n}",
        },
    },
    "en": {
        "disclaimer": "This result is a risk signal produced by automated screening and does not establish a violation. "
                      "The final conclusion is made by the competent authority after an inspection.",
        "closing": "Conclusion: recommended for review. This is a risk signal, not an accusation.",
        "sources": "Source: etender.uzex.uz, xarid.icppa.uz",
        "no_protocol": "No protocol data",
        "level": {"qizil": "Red — recommended for review", "yashil": "Green — no significant risk signal"},
        "verdict_red": lambda k, n, thr=70: f"Red: {k} of {n} rules fired (score ≥ {thr})",
        "verdict_green": lambda k, n: f"Green: {k} of {n} rules fired",
        "rules": {
            "low_comp_no_drop": ("Low competition, no price drop", "Two or fewer bidders and a price drop below 1%."),
            "captive_customer": ("Regular winner at this customer", "The winner took at least half of the customer's previous lots (at least 10 lots)."),
            "winner_never_discounts": ("Winner does not lower prices", "In at least 80% of past wins the winner barely lowered the price."),
            "single_bidder": ("Single bidder", "Only one bidder took part."),
            "repeat_pair": ("Repeat pair", "The winner has already won at this customer at least 5 times."),
            "drop_below_expected": ("Price drop below expected", "The price drop is far below normal for this level of competition (bottom 10%)."),
        },
        "features": {
            "price_drop": "price drop", "drop_vs_expected": "gap to the expected price drop", "n_participants": "number of bidders",
            "log_start": "lot value", "is_budget": "customer type", "log_cust_prior_lots": "customer's number of lots",
            "cust_prior_single_rate": "customer's share of single-bidder lots", "cust_prior_lowcomp_rate": "customer's share of low-competition lots",
            "cust_prior_lowdrop_rate": "customer's share of lots without a price drop", "winner_share_at_customer": "winner's share at this customer",
            "log_pair_prior_wins": "repeat wins of the winner–customer pair", "log_winner_prior_wins": "winner's number of wins",
            "winner_prior_lowdrop_rate": "winner's share of wins without a price drop", "log_winner_prior_customers": "winner's number of customers",
        },
        "reason": {
            "low_comp_no_drop": lambda p: (f"Only one bidder took part and the price fell by just {pct(p['drop'])}." if p["n"] == 1
                                           else f"{p['n']} bidders took part and the price fell by just {pct(p['drop'])}."),
            "captive_customer": lambda p: f"The winner took {pct(p['share'], 0)} of this customer's previous {p['cust_lots']} lots.",
            "winner_never_discounts": lambda p: f"In {pct(p['lowdrop'], 0)} of their previous {p['wins']} wins the winner barely lowered the price.",
            "single_bidder": lambda p: "Only one bidder took part.",
            "repeat_pair": lambda p: f"The winner has already won at this customer {p['pair']} times.",
            "drop_below_expected": lambda p: f"The price drop ({pct(p['drop'])}) is far below normal for this level of competition ({pct(p['expected'])}).",
            "anomaly": lambda p: f"The lot's parameters differ sharply from the overall pattern (main factor: {p['feature']}).",
            "weak": lambda p: "Several weak signals together.",
            "perennial_runner_up": lambda p: "One of the bidders has repeatedly been the reserve winner in past lots but never won.",
            "commission_concentration": lambda p: "Most past lots of a commission with this composition were won by the same firm.",
            "decorative_bidder": lambda p: "The losing bidder has always bid the starting price in past lots too.",
            "cover_pair": lambda p: "The winner and the runner-up have bid together before; the same firm won every time and the other bid slightly higher.",
            "handoff_repeat": lambda p: "Wins repeatedly pass between the same firms.",
            "fast_submissions": lambda p: "Bids were submitted less than 10 minutes apart.",
            "vat_anomaly": lambda p: "A VAT anomaly was found in a bid.",
            "subjective_decides": lambda p: "The expert (subjective) score decided the winner.",
        },
        "hint": {
            "never_beat": lambda p: f"Bid together with the winner in {p['c']} lots, and the winner won every time.",
            "always_second": lambda p: f"Always second: in {p['n2']} of {p['nb']} lots.",
            "never_won": lambda p: f"Bid in {p['nb']} lots and never won.",
            "time_gap": lambda p: f"Bid submitted {p['mins']} min apart from {p['other']}'s bid.",
            "same_tech": lambda p: f"Technical score identical to {p['other']} ({p['score']}).",
            "red_wins": lambda p: f"As a winner: {p['red']} red lots ({p['total']} wins in total).",
        },
        "rec": {
            "green": "The evaluation result can be approved. No significant risk signal.",
            "green_watch": "Level is green. The reasons below are for information only; no action is required.",
            "red": "An additional review is recommended before the contract is signed (refer to the risk unit).",
            "no_competition": "There may have been no real competition. Referring the lot to the risk unit or re-tendering is recommended.",
            "ss_strong": "There are several risk signs between bidders. Referring the lot to the Competition Committee is recommended.",
            "ss_some": "There is a risk sign between bidders. Further study is recommended.",
            "ss_none": "No significant risk signs between bidders.",
            "ss_noprot": "No protocol data: signs between bidders cannot be assessed.",
        },
        "ss_flags": {
            "perennial_runner_up": "Bidder that is always second",
            "filler_bidder": "Bidder that always loses (filler)",
            "loser_at_start": "Losing bid almost equal to the starting price (≥ 99%)",
            "fast_submissions": "Bids submitted less than 10 minutes apart",
            "cover_pair": "Cover-bid pair (prices in a constant band)",
            "same_tech": "Identical technical scores between bidders",
            "decorative_bidder": "Losing bidder always bids the starting price",
            "handoff_repeat": "Wins pass between the same firms",
        },
        "ss_level": {"strong": "Strong", "some": "Present", "none": "None", "noprot": "No protocol data"},
        "statuses": {"yangi": "New", "korib_chiqilmoqda": "Under review", "asossiz": "Unfounded",
                     "ogohlantirish": "Warning to the customer", "toxtatish": "Recommend suspending the contract"},
        "routing": {"supplier_supplier": ("Between bidders", "Also shown to the customer's commission"),
                    "customer_supplier": ("Customer–bidder", "Committee only")},
        "commission_actions": {"explain": "Explanations requested from bidders", "refer": "Referred to the Competition Committee",
                               "no_risk": "Marked as no risk"},
        "audit": {
            "status": lambda p: f"Status: {p['from']} → {p['to']}", "assign": lambda p: f"Assigned: {p['to']}",
            "unassign": lambda p: "Assignment removed", "urgent_on": lambda p: "Marked as urgent purchase",
            "urgent_off": lambda p: "Urgent purchase mark removed", "comment": lambda p: "Comment updated",
            "reason": lambda p: f"Reason: {p['text']}",
            "settings": lambda p: "Capacity settings changed (" + "; ".join(p["changes"]) + ")",
            "commission": lambda p: p["label"] + (f": {p['comment']}" if p.get("comment") else ""),
        },
        "errors": {
            "actor": "Unknown user. Choose a role.", "status": "Unknown status.",
            "urgent_stop": "Urgent purchases get a warning only, not a suspension recommendation.",
            "assignee": "The inspector number cannot exceed the number of staff.", "action": "Unknown action.",
            "no_risk_comment": "Write a comment to mark the lot as no risk.", "reason": "Write a reason for the decision.",
        },
        "pdf": {
            "title_committee": "Risk report for the Competition Committee", "title_commission": "Risk report for the customer's commission",
            "lot": "Lot No.", "made": "Prepared", "subject": "Subject", "customer": "Customer", "winner": "Winner",
            "date": "Protocol date", "start": "Starting price", "contract": "Contract value", "drop": "Price drop",
            "n": "Number of bidders", "eval": "Evaluation method", "min_score": "minimum score", "commission_size": "Commission members",
            "level_red": lambda s: f"LOT RISK LEVEL: RED ({s}/100) — recommended for review",
            "level_green": lambda s: f"LOT RISK LEVEL: GREEN ({s}/100) — no significant risk signal",
            "ss_indicator": "SIGNAL BETWEEN BIDDERS", "compare": "BIDDER COMPARISON",
            "cols": ["Rank", "Bidder", "Price (incl. VAT)", "Diff.", "Tech.", "Final", "Status", "Signals"],
            "st_disq": "Not qualified", "st_win": "Winner", "st_res": "Reserve winner", "st_ok": "Qualified",
            "winner_lot_signal": "Lot signals relate to the winner",
            "dot_note": "● — the bidder's protocol history contains a risk sign.",
            "no_protocol": "Protocol data not loaded yet. The comparison table appears once the protocol is loaded.",
            "why": "WHY IT IS FLAGGED (main reasons)", "none": "No significant risk signal.", "fired": "Rules fired",
            "anomaly": "Main factor in the anomaly model", "rec": "RECOMMENDATION", "lot_page": "Lot page", "checks": "CHECKLIST",
            "footer": "Risk signal, not an accusation", "page": lambda n: f"page {n}",
        },
    },
}


def tr(lang: str, key: str) -> Any:
    lang = norm_lang(lang)
    v: Any = T[lang]
    for k in key.split("."):
        v = v[k]
    return v


_ISO_RE = re.compile(r"ML model \(IsolationForest\)[^|]*")


def uz_reason_cleanup(text: str, feature_label: str | None) -> str:
    """Engine Uzbek text: replace the IsolationForest jargon sentence and use the decimal comma."""
    if "IsolationForest" in text:
        repl = T["uz"]["reason"]["anomaly"]({"feature": feature_label or ""}) if feature_label else \
            "Savdo parametrlari umumiy naqshdan keskin farq qiladi."
        text = _ISO_RE.sub(repl, text)
    return re.sub(r"(\d)\.(\d)", r"\1,\2", text)


# ---------------------------------------------------------------- request language
from contextvars import ContextVar  # noqa: E402

_LANG: ContextVar[str] = ContextVar("risk_lang", default="uz")


def set_current(lang: str | None) -> None:
    _LANG.set(norm_lang(lang))


def cur() -> str:
    return _LANG.get()


def t(key: str) -> Any:
    """Text in the current request's language."""
    return tr(cur(), key)
