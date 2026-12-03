// Content for the "Loyiha haqida" page in uz / ru / en. Edit here only.
// Every fact must match docs/sources.md. Leave `url: null` until a verified link exists — never invent one.
// Volume figures are read live from /api/eda (volumes) when available; the values below are fallbacks.
import { getLang, type Lang } from "../i18n/uz";

export interface Fact {
  text: string;
  source: string;
  url: string | null;
}

export interface AboutContent {
  title: string;
  lead: string;
  problem: { title: string; text: string; facts: Fact[]; pendingLink: string; sourceLabel: string };
  steps: { title: string; items: { title: string; text: string }[] };
  data: {
    title: string;
    sources: { name: string; text: string; url: string | null }[];
    volumes: { key: "etender_deals" | "icppa_lots" | "protocols"; fallback: number; label: string }[];
    attribution: string;
  };
  model: { title: string; paragraphs: string[] };
  legal: { title: string; text: string };
  routing: { title: string; rules: { title: string; text: string }[] };
  privacy: { title: string; items: string[] };
  team: { title: string; members: { name: string; role: string }[] };
  links: { title: string; items: { label: string; url: string }[] };
}

// VM-653 (01.12.2026), 2-nizom ilovasi: 25 indicators; Risk covers 8 now and 12 more with additional data
// (docs/vm653_mapping.md). Update the numbers here only.
const VM653 = { indicators: 25, now: 8, withData: 12 };

const GITHUB = "https://github.com/diyorbek20037773/risk_for_consumer_projection";
const TEAM = ["Musayev Eldor", "Ubaydullayev G'iyosiddin", "Diyorbek Ibragimov"];

const uz: AboutContent = {
  title: "Loyiha haqida",
  lead: "Risk davlat xaridlarida til biriktirish (kartel) xavfini shartnoma imzolanishidan oldin aniqlashga yordam beruvchi skrining tizimi.",
  problem: {
    title: "Muammo",
    text: "Bugun xaridlardagi kartel kelishuvlari asosan shikoyat tushgandan keyin aniqlanadi. Bu reaktiv model: shartnoma allaqachon imzolangan, mablag' sarflangan bo'ladi.",
    facts: [
      {
        text: "23 mingdan ortiq davlat xaridi tekshirilgan, ulardan 16 135 tasida 28 304 ta raqobatga zid harakat aniqlangan; 685 tasi ishtirokchilar o'rtasidagi affillanganlik, 61 tasi buyurtmachi va ishtirokchi o'rtasidagi affillanganlik.",
        source: "Raqobat qo'mitasi, anhor.uz orqali (2026-03-10)",
        url: "https://anhor.uz/news/v-goszakupkah-uzbekistana-vyjavili-bolee-28-tysjach-narushenij/", // docs/sources.md #1
      },
      {
        text: "Qoraqalpog'istonda 345 ta tender tahlil qilinib, ulardan 317 tasida 842 ta qoidabuzarlik qayd etilgan: kompaniyalar hududlarni o'zaro bo'lib olgan, ayrimlari muntazam birga qatnashib, bir xil ijrochining g'olib bo'lishiga imkon bergan.",
        source: "kursiv.media (2026-09-30)",
        url: "https://uz.kursiv.media/?p=2112645", // docs/sources.md #2
      },
      {
        text: "Prezidentning PF-259-son farmoni (26.12.2025) davlat xaridlarida raqobat va shaffoflikni kuchaytiradi: 2030-yilgacha raqobatli usullar ulushi 80%, 2026-yil 1-martdan narxlarni AI yordamida tahlil qilish moduli.",
        source: "lex.uz",
        url: "https://lex.uz/uz/acts/-7952218", // docs/sources.md #3
      },
    ],
    pendingLink: "havola tekshirilmoqda",
    sourceLabel: "Manba",
  },
  steps: {
    title: "Risk nima qiladi",
    items: [
      { title: "Ma'lumot yig'adi", text: "Ochiq portallardan amalga oshgan bitimlar va bayonnomalardagi barcha takliflarni oladi." },
      { title: "Signallarni hisoblaydi", text: "Kam raqobat, narx tushmasligi, doimiy g'olib, doim 2-o'rindagi ishtirokchi, bir xil texnik ball, takliflar orasidagi qisqa vaqt kabi belgilarni tekshiradi." },
      { title: "Ball va daraja beradi", text: "Har bir savdoga 0–100 xavf balli (yongan indikatorlar ballari yig'indisi) va ikki daraja: qizil (boshlang'ich narx ≥ 500 mln so'm va kamida 2 ta indikator, tekshiruvga tavsiya etiladi) yoki yashil. Har bir ball sabablar bilan izohlanadi." },
      { title: "Shartnomadan oldin yo'naltiradi", text: "Qizil savdolar shartnoma imzolanishidan oldin Raqobat qo'mitasi navbatiga tushadi; komissiyaga faqat ishtirokchilar o'rtasidagi belgilar ko'rsatiladi." },
    ],
  },
  data: {
    title: "Ma'lumot manbalari",
    sources: [
      { name: "etender.uzex.uz", text: "Amalga oshgan bitimlar (tanlov va tender)", url: "https://etender.uzex.uz/deals-list" },
      { name: "xarid.icppa.uz", text: "Xarid lotlari bo'yicha ochiq ma'lumot", url: "https://xarid.icppa.uz" },
      { name: "Bayonnomalar", text: "etender.uzex.uz dagi asosiy bayonnoma fayllari: barcha takliflar narxi, texnik ball, yuborilgan vaqt", url: null },
    ],
    volumes: [
      { key: "etender_deals", fallback: 91494, label: "etender bitimlari" },
      { key: "icppa_lots", fallback: 81698, label: "xarid.icppa.uz lotlari" },
      { key: "protocols", fallback: 665, label: "tahlil qilingan bayonnomalar" },
    ],
    attribution: "Manba: etender.uzex.uz, xarid.icppa.uz. Faqat ochiq e'lon qilingan ma'lumotlar ishlatiladi.",
  },
  model: {
    title: "Model qanday ishlaydi",
    paragraphs: [
      "Model v2 — 100 ballik indikator tizimi. Har bir xavf indikatori VM-653 bandiga bog'langan va faqat lot sanasigacha bo'lgan ma'lumotdan hisoblanadi. Indikator balli = 100 × og'irlik / og'irliklar yig'indisi; og'irliklar ma'lumotdan (tashqi benchmark, placebo testi, Mantel–Haenszel). Hali tasdiqlanmagan indikatorlar 0 ball oladi va \"kuzatuvda\" deb ko'rsatiladi.",
      "Qizil daraja ball chegarasi bilan emas: lotning boshlang'ich narxi ≥ 500 mln so'm, kamida 2 ta ballik indikator yongan va lot Qo'mitaning kunlik sig'imiga (inspektorlar × kuniga lot) sig'gan bo'lishi kerak. Ball faqat tekshirish navbatini tartiblaydi. Og'irliklar pilotda Qo'mitaning tasdiqlangan ishlari bilan qayta o'lchanadi.",
      "Natija xavf signali, ayblov emas. Yakuniy qarorni vakolatli organ qabul qiladi.",
    ],
  },
  legal: {
    title: "Huquqiy asos",
    text: `VM-653 (01.12.2026): davlat xaridlarida xavf indikatorlari bo'yicha sun'iy intellekt asosida avtomatik tahlil qiluvchi modullarni joriy etish (5-band). Risk ${VM653.indicators} ta indikatorning ${VM653.now} tasini hozir, ${VM653.withData} tasini qo'shimcha ma'lumot bilan qamrab oladi.`,
  },
  routing: {
    title: "Signallarni yo'naltirish qoidalari",
    rules: [
      {
        title: "Ishtirokchilar o'rtasida",
        text: "Faqat takliflar darajasidagi belgilar (doim 2-o'rindagi yoki doim yutqazadigan ishtirokchi, boshlang'ich narxga yaqin yutqazgan taklif, 10 daqiqadan kam farq, bir xil texnik ball, soxta taklif juftligi) buyurtmachi komissiyasiga ko'rsatiladi.",
      },
      {
        title: "Buyurtmachi–ishtirokchi",
        text: "Lot darajasidagi barcha qoidalar va umumiy xavf balli faqat Raqobat qo'mitasiga boradi. Komissiya ko'rinishida ular ko'rsatilmaydi, shuning uchun bunday lot boshqa lotlardan farq qilmaydi.",
      },
    ],
  },
  privacy: {
    title: "Maxfiylik va huquqiy chegaralar",
    items: [
      "Tizim hech kimni ayblamaydi: faqat \"tekshiruvga tavsiya etiladi\" degan signal beradi.",
      "Yakka tartibdagi tadbirkorlar va jismoniy shaxslar nomlari \"Niqoblash\" rejimida taxallus bilan almashtiriladi.",
      "Komissiya a'zolarining ismlari ko'rsatilmaydi, faqat umumiy son.",
      "Tizim muqobil g'olibni nomlamaydi va reytingni o'zgartirmaydi.",
      "Har bir harakat (holat, biriktirish, sabab) harakatlar jurnaliga yoziladi.",
    ],
  },
  team: {
    title: "Jamoa NeoTech",
    members: [
      { name: TEAM[0], role: "Loyiha rahbari" },
      { name: TEAM[1], role: "ML muhandisi" },
      { name: TEAM[2], role: "DevOps" },
    ],
  },
  links: { title: "Havolalar", items: [{ label: "GitHub repozitoriyasi", url: GITHUB }] },
};

const ru: AboutContent = {
  title: "О проекте",
  lead: "Risk — система скрининга, которая помогает выявлять риск сговора (картеля) в государственных закупках до подписания договора.",
  problem: {
    title: "Проблема",
    text: "Сегодня картельные соглашения в закупках выявляются в основном после поступления жалоб. Это реактивная модель: договор уже подписан, средства потрачены.",
    facts: [
      {
        text: "Проверено более 23 тысяч закупок; в 16 135 торговых процедурах выявлено 28 304 антиконкурентных действия; 685 из них — аффилированность между участниками, 61 — аффилированность заказчика и участника.",
        source: "Комитет по конкуренции, через anhor.uz (10.03.2026)",
        url: "https://anhor.uz/news/v-goszakupkah-uzbekistana-vyjavili-bolee-28-tysjach-narushenij/",
      },
      {
        text: "В Каракалпакстане проанализировано 345 тендеров, в 317 из них выявлено 842 нарушения: компании распределяли регионы между собой, а некоторые регулярно участвовали вместе, позволяя побеждать одному и тому же исполнителю.",
        source: "kursiv.media (30.09.2026)",
        url: "https://uz.kursiv.media/?p=2112645",
      },
      {
        text: "Указ Президента УП-259 (26.12.2025) усиливает конкуренцию и прозрачность в госзакупках: 80% конкурентных способов к 2030 году, модуль ИИ-анализа цен с 1 марта 2026 года.",
        source: "lex.uz",
        url: "https://lex.uz/ru/acts/-7952218",
      },
    ],
    pendingLink: "ссылка проверяется",
    sourceLabel: "Источник",
  },
  steps: {
    title: "Что делает Risk",
    items: [
      { title: "Собирает данные", text: "Получает с открытых порталов завершённые сделки и все предложения из протоколов." },
      { title: "Считает сигналы", text: "Проверяет признаки: низкая конкуренция, отсутствие снижения цены, постоянный победитель, участник всегда на 2-м месте, одинаковые технические баллы, малый интервал между предложениями." },
      { title: "Выставляет балл и уровень", text: "Каждый лот получает балл риска 0–100 (сумма баллов сработавших индикаторов) и один из двух уровней: красный (начальная цена ≥ 500 млн сум и не менее 2 индикаторов, рекомендуется к проверке) или зелёный. Каждый балл объясняется причинами." },
      { title: "Направляет до договора", text: "Красные лоты попадают в очередь Комитета по конкуренции до подписания договора; комиссии показываются только признаки между участниками." },
    ],
  },
  data: {
    title: "Источники данных",
    sources: [
      { name: "etender.uzex.uz", text: "Завершённые сделки (конкурсы и тендеры)", url: "https://etender.uzex.uz/deals-list" },
      { name: "xarid.icppa.uz", text: "Открытые данные по лотам закупок", url: "https://xarid.icppa.uz" },
      { name: "Протоколы", text: "Основные протоколы на etender.uzex.uz: цены всех предложений, технические баллы, время подачи", url: null },
    ],
    volumes: [
      { key: "etender_deals", fallback: 91494, label: "сделки etender" },
      { key: "icppa_lots", fallback: 81698, label: "лоты xarid.icppa.uz" },
      { key: "protocols", fallback: 665, label: "проанализированные протоколы" },
    ],
    attribution: "Источник: etender.uzex.uz, xarid.icppa.uz. Используются только открыто опубликованные данные.",
  },
  model: {
    title: "Как работает модель",
    paragraphs: [
      "Модель v2 — 100-балльная система индикаторов. Каждый индикатор риска привязан к пункту VM-653 и считается только по данным до даты лота. Балл индикатора = 100 × вес / сумма весов; веса получены из данных (внешний бенчмарк, плацебо-тест, Мантель–Хензель). Ещё не подтверждённые индикаторы получают 0 баллов и показываются как «под наблюдением».",
      "Красный уровень задаётся не порогом балла: начальная цена лота ≥ 500 млн сум, должны сработать не менее 2 индикаторов с баллами, и лот должен войти в дневную мощность Комитета (инспекторы × лотов в день). Балл лишь упорядочивает очередь проверки. Веса будут перекалиброваны в пилоте на подтверждённых делах Комитета.",
      "Результат — сигнал риска, а не обвинение. Окончательное решение принимает уполномоченный орган.",
    ],
  },
  legal: {
    title: "Правовая основа",
    text: `ПКМ-653 (01.12.2026): внедрение модулей автоматического анализа на основе искусственного интеллекта по индикаторам риска в государственных закупках (пункт 5). Risk охватывает ${VM653.now} из ${VM653.indicators} индикаторов уже сейчас и ещё ${VM653.withData} — при наличии дополнительных данных.`,
  },
  routing: {
    title: "Правила маршрутизации сигналов",
    rules: [
      {
        title: "Между участниками",
        text: "Комиссии заказчика показываются только признаки уровня предложений (участник всегда на 2-м месте или всегда проигрывает, проигравшее предложение около стартовой цены, разница менее 10 минут, одинаковые технические баллы, пара прикрывающих предложений).",
      },
      {
        title: "Заказчик–участник",
        text: "Все правила уровня лота и общий балл риска направляются только в Комитет по конкуренции. В кабинете комиссии они не показываются, поэтому такой лот ничем не отличается от других.",
      },
    ],
  },
  privacy: {
    title: "Конфиденциальность и правовые рамки",
    items: [
      "Система никого не обвиняет: она выдаёт только сигнал «рекомендуется к проверке».",
      "Имена индивидуальных предпринимателей и физических лиц в режиме «Маскирование» заменяются псевдонимами.",
      "Имена членов комиссий не показываются, только их общее число.",
      "Система не называет альтернативного победителя и не меняет рейтинг.",
      "Каждое действие (статус, назначение, причина) записывается в журнал действий.",
    ],
  },
  team: {
    title: "Команда NeoTech",
    members: [
      { name: TEAM[0], role: "Руководитель проекта" },
      { name: TEAM[1], role: "ML-инженер" },
      { name: TEAM[2], role: "DevOps" },
    ],
  },
  links: { title: "Ссылки", items: [{ label: "Репозиторий на GitHub", url: GITHUB }] },
};

const en: AboutContent = {
  title: "About",
  lead: "Risk is a screening system that helps detect collusion (cartel) risk in public procurement before the contract is signed.",
  problem: {
    title: "The problem",
    text: "Today procurement cartels are mostly detected only after a complaint. This is a reactive model: the contract is already signed and the money spent.",
    facts: [
      {
        text: "Over 23,000 procurements were reviewed; 28,304 anti-competitive actions were found in 16,135 procedures, including 685 cases of affiliation between bidders and 61 between the customer and a bidder.",
        source: "Competition Committee, via anhor.uz (10 Mar 2026)",
        url: "https://anhor.uz/news/v-goszakupkah-uzbekistana-vyjavili-bolee-28-tysjach-narushenij/",
      },
      {
        text: "In Karakalpakstan, 345 tenders were analysed and 842 violations found in 317 of them: companies split regions among themselves and some regularly bid together, letting the same contractor win.",
        source: "kursiv.media (30 Sep 2026)",
        url: "https://uz.kursiv.media/?p=2112645",
      },
      {
        text: "Presidential Decree PF-259 (26.12.2025) strengthens competition and transparency in public procurement: 80% competitive methods by 2030 and an AI price-analysis module from 1 March 2026.",
        source: "lex.uz",
        url: "https://lex.uz/uz/acts/-7952218",
      },
    ],
    pendingLink: "link being verified",
    sourceLabel: "Source",
  },
  steps: {
    title: "What Risk does",
    items: [
      { title: "Collects data", text: "Takes completed deals and every bid from the protocols published on open portals." },
      { title: "Computes signals", text: "Checks signs such as low competition, no price drop, a regular winner, a bidder that is always second, identical technical scores and bids submitted minutes apart." },
      { title: "Scores and grades", text: "Every lot gets a 0–100 risk score (the sum of the points of the indicators that fired) and one of two levels: red (start price ≥ 500 mln UZS and at least 2 indicators, recommended for review) or green. Every score comes with its reasons." },
      { title: "Routes before the contract", text: "Red lots enter the Competition Committee's queue before the contract is signed; the commission sees only signs between bidders." },
    ],
  },
  data: {
    title: "Data sources",
    sources: [
      { name: "etender.uzex.uz", text: "Completed deals (tenders and competitions)", url: "https://etender.uzex.uz/deals-list" },
      { name: "xarid.icppa.uz", text: "Open data on procurement lots", url: "https://xarid.icppa.uz" },
      { name: "Protocols", text: "Main protocol files on etender.uzex.uz: all bid prices, technical scores, submission times", url: null },
    ],
    volumes: [
      { key: "etender_deals", fallback: 91494, label: "etender deals" },
      { key: "icppa_lots", fallback: 81698, label: "xarid.icppa.uz lots" },
      { key: "protocols", fallback: 665, label: "protocols analysed" },
    ],
    attribution: "Source: etender.uzex.uz, xarid.icppa.uz. Only openly published data is used.",
  },
  model: {
    title: "How the model works",
    paragraphs: [
      "Model v2 is a 100-point indicator system. Every risk indicator is tied to a VM-653 item and computed only from data before the lot's date. Indicator points = 100 × weight / sum of weights; the weights come from the data (external benchmark, placebo test, Mantel–Haenszel). Indicators not validated yet get 0 points and are shown as \"observed only\".",
      "Red is not a score threshold: the lot's start price must be ≥ 500 mln UZS, at least 2 point-carrying indicators must fire and the lot must fit the Committee's daily capacity (inspectors × lots per day). The score only orders the review queue. The weights will be recalibrated in the pilot on the Committee's confirmed cases.",
      "The result is a risk signal, not an accusation. The final decision belongs to the competent authority.",
    ],
  },
  legal: {
    title: "Legal basis",
    text: `Resolution No. 653 (01.12.2026): introduce AI-based modules that automatically analyse risk indicators in public procurement (item 5). Risk covers ${VM653.now} of the ${VM653.indicators} indicators now and ${VM653.withData} more with additional data.`,
  },
  routing: {
    title: "Signal routing rules",
    rules: [
      {
        title: "Between bidders",
        text: "Only bid-level signs (a bidder that is always second or always loses, a losing bid close to the starting price, bids less than 10 minutes apart, identical technical scores, a cover-bid pair) are shown to the customer's commission.",
      },
      {
        title: "Customer–bidder",
        text: "All lot-level rules and the overall risk score go to the Competition Committee only. They are not shown in the commission desk, so such a lot looks no different from any other.",
      },
    ],
  },
  privacy: {
    title: "Privacy and legal limits",
    items: [
      "The system accuses no one: it only gives a \"recommended for review\" signal.",
      "Names of sole traders and individuals are replaced by aliases in \"Pseudonymise\" mode.",
      "Commission members' names are never shown, only their number.",
      "The system never names an alternative winner and never changes the ranking.",
      "Every action (status, assignment, reason) is written to the activity log.",
    ],
  },
  team: {
    title: "Team NeoTech",
    members: [
      { name: TEAM[0], role: "Project lead" },
      { name: TEAM[1], role: "ML engineer" },
      { name: TEAM[2], role: "DevOps" },
    ],
  },
  links: { title: "Links", items: [{ label: "GitHub repository", url: GITHUB }] },
};

const BY_LANG: Record<Lang, AboutContent> = { uz, ru, en };

export function getAbout(): AboutContent {
  return BY_LANG[getLang()];
}
