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
    """Decimal in the request language: comma for uz/ru, point for en."""
    s = f"{x:.{nd}f}"
    return s if cur() == "en" else s.replace(".", ",")


def loc_num(s: str) -> str:
    """A formatted number string with the request language's decimal separator."""
    return s if cur() == "en" else s.replace(".", ",")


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
        "verdict_red": lambda n: f"Bu lotda {n} ta indikator yongan. Qizil: boshlang'ich narx ≥ 500 mln so'm, kamida 2 ta indikator va kunlik navbatga sig'gan.",
        "verdict_green": lambda n: (f"Bu lotda {n} ta indikator yongan. Yashil: 2 ta indikator bor, lekin boshlang'ich narx 500 mln so'mdan kam yoki lot kunlik navbatga sig'madi."
                                    if n >= 2 else f"Bu lotda {n} ta indikator yongan. Yashil: qizil uchun boshlang'ich narx ≥ 500 mln so'm, kamida 2 ta indikator va kunlik navbatga sig'ish kerak."),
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
            "green_capacity": "Daraja yashil: 2 ta indikator yongan, lekin lot bugungi kunlik navbatga sig'madi. Navbat bo'shaganda ko'rib chiqish mumkin.",
            "red_pre": "Shartnoma imzolanishidan oldin qo'shimcha tekshiruv tavsiya etiladi (risk bo'limiga yuborish).",
            "red": "Shartnoma allaqachon imzolangan: shartnoma ijrosi va to'lovlarni qo'shimcha tekshirish tavsiya etiladi (risk bo'limiga yuborish).",
            "no_competition_pre": "Haqiqiy raqobat bo'lmagan bo'lishi mumkin. Savdoni risk bo'limiga yuborish yoki qayta e'lon qilish tavsiya etiladi.",
            "no_competition": "Haqiqiy raqobat bo'lmagan bo'lishi mumkin. Shartnoma imzolangan: savdoni risk bo'limiga yuborish tavsiya etiladi.",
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
            "level_red": lambda s: f"LOT XAVF DARAJASI: QIZIL — tekshiruvga tavsiya etiladi · Xavf balli (0–100): {s}",
            "level_green": lambda s: f"LOT XAVF DARAJASI: YASHIL — sezilarli xavf signali yo'q · Xavf balli (0–100): {s}",
            "ss_indicator": "ISHTIROKCHILAR O'RTASIDAGI SIGNAL", "compare": "ISHTIROKCHILARNI SOLISHTIRISH",
            "cols": ["O'rin", "Ishtirokchi", "Narx (QQS bilan)", "Narx farqi", "Tex. ball", "Yakuniy", "Holat", "Signallar"],
            "st_disq": "Malakadan o'tmagan", "st_win": "G'olib", "st_res": "Zaxira g'olib", "st_ok": "Muvofiq",
            "winner_lot_signal": "Lot signallari g'olibga tegishli",
            "dot_note": "● — ishtirokchi bo'yicha bayonnomalar tarixidan xavf belgisi mavjud.",
            "no_protocol": "Bayonnoma ma'lumoti hali yuklanmagan. Solishtirish jadvali bayonnoma yuklangandan keyin paydo bo'ladi.",
            "why": "XAVF INDIKATORLARI VA BALLARI", "none": "Sezilarli xavf signali yo'q.", "fired": "Ishga tushgan qoidalar",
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
        "verdict_red": lambda n: f"В этом лоте сработало индикаторов: {n}. Красный: начальная цена ≥ 500 млн сум, не менее 2 индикаторов и лот вошёл в дневную очередь.",
        "verdict_green": lambda n: (f"В этом лоте сработало индикаторов: {n}. Зелёный: 2 индикатора есть, но начальная цена ниже 500 млн сум или лот не вошёл в сегодняшнюю дневную очередь."
                                    if n >= 2 else f"В этом лоте сработало индикаторов: {n}. Зелёный: для красного нужны начальная цена ≥ 500 млн сум, не менее 2 индикаторов и место в дневной очереди."),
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
            "green_capacity": "Уровень зелёный: сработали 2 индикатора, но лот не вошёл в сегодняшнюю дневную очередь. Его можно рассмотреть, когда очередь освободится.",
            "red_pre": "До подписания договора рекомендуется дополнительная проверка (направить в отдел рисков).",
            "red": "Договор уже подписан: рекомендуется дополнительно проверить исполнение договора и платежи (направить в отдел рисков).",
            "no_competition_pre": "Реальной конкуренции могло не быть. Рекомендуется направить торги в отдел рисков или объявить их повторно.",
            "no_competition": "Реальной конкуренции могло не быть. Договор подписан: рекомендуется направить торги в отдел рисков.",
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
            "level_red": lambda s: f"УРОВЕНЬ РИСКА ЛОТА: КРАСНЫЙ — рекомендуется к проверке · Балл риска (0–100): {s}",
            "level_green": lambda s: f"УРОВЕНЬ РИСКА ЛОТА: ЗЕЛЁНЫЙ — значимых сигналов риска нет · Балл риска (0–100): {s}",
            "ss_indicator": "СИГНАЛ МЕЖДУ УЧАСТНИКАМИ", "compare": "СРАВНЕНИЕ УЧАСТНИКОВ",
            "cols": ["Место", "Участник", "Цена (с НДС)", "Разница", "Тех. балл", "Итог", "Статус", "Сигналы"],
            "st_disq": "Не прошёл квалификацию", "st_win": "Победитель", "st_res": "Резервный победитель", "st_ok": "Соответствует",
            "winner_lot_signal": "Сигналы лота относятся к победителю",
            "dot_note": "● — по истории протоколов у участника есть признак риска.",
            "no_protocol": "Данные протокола ещё не загружены. Таблица сравнения появится после загрузки протокола.",
            "why": "ИНДИКАТОРЫ РИСКА И БАЛЛЫ", "none": "Значимых сигналов риска нет.", "fired": "Сработавшие правила",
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
        "verdict_red": lambda n: f"{n} indicators fired on this lot. Red: start price ≥ 500 mln UZS, at least 2 indicators and the lot fits the daily review queue.",
        "verdict_green": lambda n: (f"{n} indicators fired on this lot. Green: 2 indicators are present, but the start price is below 500 mln UZS or the lot did not fit today's daily queue."
                                    if n >= 2 else f"{n} indicator(s) fired on this lot. Green: red needs a start price ≥ 500 mln UZS, at least 2 indicators and a place in the daily queue."),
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
            "green_capacity": "Level is green: 2 indicators fired, but the lot did not fit today's daily queue. It can be reviewed once the queue frees up.",
            "red_pre": "An additional review is recommended before the contract is signed (refer to the risk unit).",
            "red": "The contract is already signed: an additional review of contract performance and payments is recommended (refer to the risk unit).",
            "no_competition_pre": "There may have been no real competition. Referring the lot to the risk unit or re-tendering is recommended.",
            "no_competition": "There may have been no real competition. The contract is signed: referring the lot to the risk unit is recommended.",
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
            "level_red": lambda s: f"LOT RISK LEVEL: RED — recommended for review · Risk score (0–100): {s}",
            "level_green": lambda s: f"LOT RISK LEVEL: GREEN — no significant risk signal · Risk score (0–100): {s}",
            "ss_indicator": "SIGNAL BETWEEN BIDDERS", "compare": "BIDDER COMPARISON",
            "cols": ["Rank", "Bidder", "Price (incl. VAT)", "Diff.", "Tech.", "Final", "Status", "Signals"],
            "st_disq": "Not qualified", "st_win": "Winner", "st_res": "Reserve winner", "st_ok": "Qualified",
            "winner_lot_signal": "Lot signals relate to the winner",
            "dot_note": "● — the bidder's protocol history contains a risk sign.",
            "no_protocol": "Protocol data not loaded yet. The comparison table appears once the protocol is loaded.",
            "why": "RISK INDICATORS AND POINTS", "none": "No significant risk signal.", "fired": "Rules fired",
            "anomaly": "Main factor in the anomaly model", "rec": "RECOMMENDATION", "lot_page": "Lot page", "checks": "CHECKLIST",
            "footer": "Risk signal, not an accusation", "page": lambda n: f"page {n}",
        },
    },
}



# ---------------------------------------------------------------- model v2 indicators (100-point system)
def _ln(s: Any) -> str:
    """A number taken from the engine's Uzbek text, with the request language's decimal separator."""
    s = str(s)
    return s.replace(",", ".") if cur() == "en" else s.replace(".", ",")


def _nth(p: dict, i: int, default: str) -> str:
    nums = p.get("nums") or []
    return _ln(nums[i]) if len(nums) > i else default


# Short indicator names (points table, lot card, PDF).
IND_LABELS: dict[str, dict[str, str]] = {
    "uz": {
        "low_comp_no_drop": "Kam raqobat, narx tushmagan", "single_bidder": "Yagona ishtirokchi",
        "winner_never_discounts": "G'olib narxni tushirmaydi", "drop_below_expected": "Narx pasayishi kutilganidan past",
        "handoff_repeat": "Takroriy lot o'tkazish", "cover_pair": "Soxta taklif juftligi", "refusal_ring": "Rad etish halqasi",
        "fast_submissions": "Takliflar ≤10 daqiqa farq", "registered_same_period": "Bir davrda ro'yxatdan o'tgan",
        "commission_concentration": "Komissiya konsentratsiyasi", "captive_customer": "Buyurtmachida doimiy g'olib",
        "perennial_runner_up": "Doimiy 2-o'rin", "repeat_pair": "Takroriy juftlik", "vat_anomaly": "QQS anomaliyasi",
        "decorative_bidder": "Ko'rinish uchun ishtirokchi", "subjective_decides": "Ekspert bali hal qilgan",
        "inn_history": "INN tarixidagi hodisalar", "same_address": "Bir xil manzil", "near_address": "Yaqin manzil",
        "new_firm_winner": "Yangi firma g'olib", "customer_supplier_address": "Buyurtmachi va g'olib manzili",
        "brand_in_spec": "Texnik topshiriqda brend", "info_leak": "Ma'lumot sizishi belgisi",
    },
    "ru": {
        "low_comp_no_drop": "Низкая конкуренция без снижения цены", "single_bidder": "Единственный участник",
        "winner_never_discounts": "Победитель не снижает цену", "drop_below_expected": "Снижение цены ниже ожидаемого",
        "handoff_repeat": "Повторная передача лота", "cover_pair": "Пара прикрывающих предложений", "refusal_ring": "Кольцо отказов",
        "fast_submissions": "Предложения с разницей ≤10 мин", "registered_same_period": "Регистрация в один период",
        "commission_concentration": "Концентрация комиссии", "captive_customer": "Постоянный победитель у заказчика",
        "perennial_runner_up": "Постоянное 2-е место", "repeat_pair": "Повторяющаяся пара", "vat_anomaly": "Аномалия НДС",
        "decorative_bidder": "Декоративный участник", "subjective_decides": "Решил экспертный балл",
        "inn_history": "События в истории ИНН", "same_address": "Одинаковый адрес", "near_address": "Близкий адрес",
        "new_firm_winner": "Победитель — новая фирма", "customer_supplier_address": "Адрес заказчика и победителя",
        "brand_in_spec": "Бренд в техзадании", "info_leak": "Признак утечки информации",
    },
    "en": {
        "low_comp_no_drop": "Low competition, no price drop", "single_bidder": "Single bidder",
        "winner_never_discounts": "Winner never discounts", "drop_below_expected": "Price drop below expected",
        "handoff_repeat": "Repeated lot hand-over", "cover_pair": "Cover-bid pair", "refusal_ring": "Refusal ring",
        "fast_submissions": "Bids ≤10 min apart", "registered_same_period": "Registered in the same period",
        "commission_concentration": "Commission concentration", "captive_customer": "Regular winner at the customer",
        "perennial_runner_up": "Perennial runner-up", "repeat_pair": "Repeat pair", "vat_anomaly": "VAT anomaly",
        "decorative_bidder": "Decorative bidder", "subjective_decides": "Expert score decided",
        "inn_history": "INN history events", "same_address": "Same address", "near_address": "Nearby address",
        "new_firm_winner": "New firm wins", "customer_supplier_address": "Customer–winner address",
        "brand_in_spec": "Brand in the specification", "info_leak": "Possible information leak",
    },
}

# ru/en sentences for the v2 indicators (uz uses the engine's own text). `p["nums"]` = numbers parsed from it.
_REASON_V2: dict[str, dict[str, Any]] = {
    "ru": {
        "refusal_ring": lambda p: "Победитель входил в замкнутое кольцо отказов (3–4 фирмы) или во взаимную передачу лотов в прошлых цепочках отказов.",
        "handoff_repeat": lambda p: "После отказа победителя лот перешёл к резервному победителю; такая передача между этими двумя фирмами уже была раньше.",
        "fast_submissions": lambda p: f"Два предложения поданы с разницей менее {_nth(p, 0, '10')} мин.",
        "new_firm_winner": lambda p: f"Фирма-победитель зарегистрирована менее чем за {_nth(p, 0, '6')} мес. до торгов.",
        "inn_history": lambda p: (f"В истории ИНН победителя или участников до этой даты зафиксировано событий риска: {_nth(p, 0, '—')} "
                                  "(резервный победитель без побед, цена близко к цене победителя, предложение по стартовой цене, проверка квалификации)."),
        "brand_in_spec": lambda p: "В предмете закупки указан конкретный бренд или модель без слова «эквивалент».",
        "vat_anomaly": lambda p: "В одном из предложений сумма НДС необычно мала относительно цены.",
        "cover_pair": lambda p: (f"Победитель и фирма на {_nth(p, 0, '2')}-м месте и раньше участвовали вместе; каждый раз побеждала та же фирма, "
                                 f"а вторая предлагала цену менее чем на {_nth(p, 1, '—')}% выше."),
        "info_leak": lambda p: (f"Победитель подал предложение последним, и оно дешевле предложения на {_nth(p, 0, '2')}-м месте менее чем на "
                                f"{_nth(p, 1, '—')}%; у этого заказчика такое уже бывало."),
        "registered_same_period": lambda p: f"Два участника зарегистрированы с разницей не более {_nth(p, 0, '—')} дн.",
        "subjective_decides": lambda p: "При балльной оценке самое дешёвое предложение не победило (победителя определил технический балл); у этого заказчика такое уже бывало.",
        "decorative_bidder": lambda p: "Проигравший участник и в прошлых торгах всегда подавал предложение, равное стартовой цене.",
        "commission_concentration": lambda p: "Более половины прошлых лотов комиссии этого состава выиграла та же фирма.",
        "same_address": lambda p: "Юридические адреса двух участников в госреестре совпадают.",
        "near_address": lambda p: "Юридические адреса двух участников в госреестре находятся рядом.",
        "customer_supplier_address": lambda p: "Адрес победителя совпадает с адресом заказчика или находится рядом с ним.",
        "perennial_runner_up": lambda p: (f"Один из участников в прошлых торгах не менее {_nth(p, 0, '—')} раз был резервным победителем и выигрывал "
                                          f"значительно реже ожидаемого (биномиальный тест, p < {_nth(p, 1, '0.05')})."),
    },
    "en": {
        "refusal_ring": lambda p: "The winner was part of a closed refusal loop (3–4 firms) or a reciprocal lot hand-over in earlier refusal chains.",
        "handoff_repeat": lambda p: "The lot passed to the reserve winner after the winner refused; such a hand-over between these two firms has happened before.",
        "fast_submissions": lambda p: f"Two bids were submitted less than {_nth(p, 0, '10')} minutes apart.",
        "new_firm_winner": lambda p: f"The winning firm was registered less than {_nth(p, 0, '6')} months before the tender.",
        "inn_history": lambda p: (f"The INN history of the winner or bidders shows {_nth(p, 0, '—')} risk events up to this date "
                                  "(reserve winner that never wins, price close to the winner's, bid at the starting price, qualification check)."),
        "brand_in_spec": lambda p: "The subject of the purchase names a specific brand or model without the word \"equivalent\".",
        "vat_anomaly": lambda p: "In one bid the VAT amount is unusually small relative to the price.",
        "cover_pair": lambda p: (f"The winner and the firm in place {_nth(p, 0, '2')} have bid together before; the same firm won every time "
                                 f"and the other bid less than {_nth(p, 1, '—')}% higher."),
        "info_leak": lambda p: (f"The winner submitted last and was less than {_nth(p, 1, '—')}% cheaper than place {_nth(p, 0, '2')}; "
                                "this has happened at this customer before."),
        "registered_same_period": lambda p: f"Two bidders were registered within {_nth(p, 0, '—')} days of each other.",
        "subjective_decides": lambda p: "In a points-based lot the cheapest bid did not win (the technical score decided); this has happened at this customer before.",
        "decorative_bidder": lambda p: "The losing bidder has always bid the starting price in past lots too.",
        "commission_concentration": lambda p: "More than half of the past lots of a commission with this composition were won by the same firm.",
        "same_address": lambda p: "Two bidders have the same legal address in the state register.",
        "near_address": lambda p: "Two bidders' legal addresses in the state register are next to each other.",
        "customer_supplier_address": lambda p: "The winner's address matches or is next to the customer's address.",
        "perennial_runner_up": lambda p: (f"One of the bidders was the reserve winner at least {_nth(p, 0, '—')} times in past lots and won far less "
                                          f"often than expected (binomial test, p < {_nth(p, 1, '0.05')})."),
    },
}
for _lg, _m in _REASON_V2.items():
    T[_lg]["reason"].update(_m)

# "What to check" steps (uz = the engine's own text; these are the ru/en versions, one per indicator).
CHECKS: dict[str, dict[str, str]] = {
    "ru": {
        "low_comp_no_drop": "Проверьте, почему участников было мало: срок объявления, требования и отстранённые участники.",
        "drop_below_expected": "Сравните снижение цены с похожими торгами этой категории.",
        "captive_customer": "Изучите последние договоры заказчика с этим поставщиком и состав комиссии.",
        "repeat_pair": "Проверьте связь между победителем и заказчиком (учредитель, руководитель, адрес).",
        "winner_never_discounts": "Сравните цены победителя с рыночной ценой на похожий товар.",
        "handoff_repeat": "Проверьте историю передачи лотов между двумя фирмами и удержан ли задаток.",
        "refusal_ring": "Проверьте учредителей, адреса и историю взаимных передач лотов фирм кольца (страница группы).",
        "single_bidder": "Проверьте, не ограничивало ли техническое задание конкуренцию (бренд, требования к опыту).",
        "fast_submissions": "Запросите у UZEX IP-адреса подачи предложений и владельцев ЭЦП.",
        "new_firm_winner": "Проверьте опыт недавно созданного победителя и его связь с заказчиком.",
        "inn_history": "Изучите прошлые события в истории ИНН фирмы (профиль компании).",
        "brand_in_spec": "Проверьте, подпадает ли указание конкретного бренда/модели под законное исключение (обслуживание имеющегося оборудования).",
        "vat_anomaly": "Запросите, как был рассчитан НДС и кто подготовил предложение.",
        "cover_pair": "Запросите у UZEX автора, шаблон и IP-адрес подачи обоих предложений.",
        "info_leak": "Проверьте, кто имел доступ к ценам конкурентов до вскрытия предложений (журналы системы, секретарь комиссии).",
        "registered_same_period": "Проверьте, не совпадают ли учредители фирм, созданных в одно время.",
        "subjective_decides": "Проверьте обоснованность технических баллов и комментариев экспертов.",
        "decorative_bidder": "Проверьте, пытался ли проигравший действительно победить: посмотрите его предложения в других торгах.",
        "commission_concentration": "Проверьте отсутствие конфликта интересов между членами комиссии и победителем.",
        "same_address": "Сравните по госреестру учредителей и руководителей участников с одним адресом.",
        "near_address": "Сравните по госреестру учредителей и руководителей участников с близкими адресами.",
        "customer_supplier_address": "Проверьте связь между заказчиком и победителем с совпадающим или близким адресом.",
        "perennial_runner_up": "Сравните учредителей и руководителей постоянного второго участника и победителя.",
    },
    "en": {
        "low_comp_no_drop": "Check why so few bidders took part: notice period, requirements and excluded bidders.",
        "drop_below_expected": "Compare the price drop with similar lots in this category.",
        "captive_customer": "Review the customer's recent contracts with this supplier and the commission's composition.",
        "repeat_pair": "Check links between the winner and the customer (founder, director, address).",
        "winner_never_discounts": "Compare the winner's prices with the market price of similar goods.",
        "handoff_repeat": "Check the history of lot hand-overs between the two firms and whether the deposit was kept.",
        "refusal_ring": "Check the founders, addresses and mutual lot hand-over history of the firms in the ring (group page).",
        "single_bidder": "Check that the specification did not restrict competition (brand, experience requirements).",
        "fast_submissions": "Ask UZEX for the IP addresses and e-signature holders behind the bids.",
        "new_firm_winner": "Check the experience of the newly registered winner and any link to the customer.",
        "inn_history": "Review the earlier events in the firm's INN history (company profile).",
        "brand_in_spec": "Check whether naming a specific brand/model falls under a legal exception (servicing existing equipment).",
        "vat_anomaly": "Ask how the VAT was calculated and who prepared the bid.",
        "cover_pair": "Ask UZEX for the author, template and submission IP address of both bids.",
        "info_leak": "Check who could access competitors' prices before the bids were opened (system logs, commission secretary).",
        "registered_same_period": "Check that the founders of the firms registered at the same time are not the same.",
        "subjective_decides": "Check that the technical scores and expert comments are justified.",
        "decorative_bidder": "Check whether the losing firm really tried to win: look at its bids in other lots.",
        "commission_concentration": "Check for conflicts of interest between commission members and the winner.",
        "same_address": "Compare the founders and directors of bidders at the same address in the state register.",
        "near_address": "Compare the founders and directors of bidders at nearby addresses in the state register.",
        "customer_supplier_address": "Check links between the customer and the winner at the same or a nearby address.",
        "perennial_runner_up": "Compare the founders and directors of the perennial runner-up and the winner.",
    },
}

# Points table / lot card / PDF labels for the 100-point system.
POINTS: dict[str, dict[str, Any]] = {
    "uz": {
        "score_label": "Xavf balli (0–100)",
        "score_hint": "Har bir xavf indikatori o'z balliga ega; ball qancha yuqori bo'lsa, signal shuncha ko'p. "
                      "Bu ayb emas — tekshirish navbatini belgilaydi.",
        "observed": "kuzatuvda", "observed_note": "ball berilmagan — tasdiqlash uchun holatlar yetarli emas",
        "cols": ["Indikator", "Ball", "Sabab", "Tekshirish", "VM-653"], "total": "Jami ball",
        "rule": "Lot balli = yongan indikatorlar ballari yig'indisi. Qizil: boshlang'ich narx ≥ 500 mln so'm, kamida 2 ta ballik indikator va lot Qo'mitaning "
                "kunlik navbatiga sig'gan (inspektorlar × kuniga lot).",
        "route": {"A": "Ishtirokchilar o'rtasida", "B": "Buyurtmachi–ishtirokchi"},
    },
    "ru": {
        "score_label": "Балл риска (0–100)",
        "score_hint": "У каждого индикатора риска свой балл; чем выше балл, тем больше сигналов. "
                      "Это не обвинение — балл определяет очередь проверки.",
        "observed": "под наблюдением", "observed_note": "балл не присвоен — недостаточно случаев для подтверждения",
        "cols": ["Индикатор", "Балл", "Причина", "Проверка", "VM-653"], "total": "Итого баллов",
        "rule": "Балл лота = сумма баллов сработавших индикаторов. Красный: начальная цена ≥ 500 млн сум, не менее 2 индикаторов с баллами и лот вошёл "
                "в дневную очередь Комитета (инспекторы × лотов в день).",
        "route": {"A": "Между участниками", "B": "Заказчик–участник"},
    },
    "en": {
        "score_label": "Risk score (0–100)",
        "score_hint": "Each risk indicator carries its own points; the higher the score, the more signals. "
                      "It is not guilt — it sets the review queue.",
        "observed": "observed only", "observed_note": "no points yet — not enough cases to validate",
        "cols": ["Indicator", "Points", "Reason", "Check", "VM-653"], "total": "Total points",
        "rule": "Lot score = sum of the points of the indicators that fired. Red: start price ≥ 500 mln UZS, at least 2 indicators with points and the lot "
                "fits the Committee's daily queue (inspectors × lots per day).",
        "route": {"A": "Between bidders", "B": "Customer–bidder"},
    },
}

# docs/model_v2.md "Manba" column phrases -> ru/en (longest first).
_SOURCE_TR: dict[str, list[tuple[str, str]]] = {
    "ru": [("tashqi benchmark (narx skrininglari)", "внешний бенчмарк (ценовые скрининги)"),
           ("ekspert (VM-653 №25; y o'lchay olmaydi)", "экспертная оценка (VM-653 №25; цель не измеряет)"),
           ("placebo testi (kuzatilgan ÷ tasodifiy)", "плацебо-тест (наблюдаемое ÷ случайное)"),
           ("placebo: tasodifdan farqsiz", "плацебо: не отличается от случайного"),
           ("tanlanmagan bayonnomalar (MH)", "невыборочные протоколы (MH)"),
           ("lotlar, 12 oy CAL_END gacha (MH)", "лоты, 12 мес. до CAL_END (MH)"), (", kam", ", мало случаев")],
    "en": [("tashqi benchmark (narx skrininglari)", "external benchmark (price screens)"),
           ("ekspert (VM-653 №25; y o'lchay olmaydi)", "expert (VM-653 No.25; the target cannot measure it)"),
           ("placebo testi (kuzatilgan ÷ tasodifiy)", "placebo test (observed ÷ random)"),
           ("placebo: tasodifdan farqsiz", "placebo: no different from random"),
           ("tanlanmagan bayonnomalar (MH)", "unselected protocols (MH)"),
           ("lotlar, 12 oy CAL_END gacha (MH)", "lots, 12 months to CAL_END (MH)"), (", kam", ", few cases")],
}


def source_text(s: str) -> str:
    for a, b in _SOURCE_TR.get(cur(), []):
        s = s.replace(a, b)
    return s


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
