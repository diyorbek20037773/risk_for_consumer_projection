// Content and numbers for the "Loyiha haqida" page. Edit here only.
// Every fact must match docs/sources.md. Leave `url: null` until a verified link exists — never invent one.

export interface Fact {
  text: string;
  source: string;
  url: string | null;
}

export const about = {
  title: "Loyiha haqida",
  lead: "Risk davlat xaridlarida til biriktirish (kartel) xavfini shartnoma imzolanishidan oldin aniqlashga yordam beruvchi skrining tizimi.",

  problem: {
    title: "Muammo",
    text: "Bugun xaridlardagi kartel kelishuvlari asosan shikoyat tushgandan keyin aniqlanadi. Bu reaktiv model: shartnoma allaqachon imzolangan, mablag' sarflangan bo'ladi.",
    facts: [
      {
        text: "2025-yilda 16 135 ta davlat xaridida 28 304 ta raqobatga qarshi harakat aniqlangan; 685 tasi ishtirokchilar o'rtasidagi affillanganlik, 61 tasi buyurtmachi va ishtirokchi o'rtasidagi affillanganlik.",
        source: "Raqobat qo'mitasi, daryo.uz orqali",
        url: null, // docs/sources.md #1 — URL TODO
      },
      {
        text: "Qoraqalpog'istonda 2026-yil birinchi yarmida 345 ta tender tahlil qilinib, 842 ta qoidabuzarlik qayd etilgan: ishtirokchilar hududlarni bo'lishgan, bir xil firmalar doim birga qatnashgan va biri doim yutgan.",
        source: "kursiv.media",
        url: null, // docs/sources.md #2 — URL TODO
      },
      {
        text: "Prezidentning PF-259-son farmoni (26.12.2025) davlat xaridlarida raqobat va shaffoflikni kuchaytiradi; xarid natijalarini maxsus portalda e'lon qilish majburiy bo'ladi.",
        source: "lex.uz",
        url: null, // docs/sources.md #3 — URL TODO
      },
    ] as Fact[],
    pendingLink: "havola tekshirilmoqda",
  },

  steps: {
    title: "Risk nima qiladi",
    items: [
      { title: "Ma'lumot yig'adi", text: "Ochiq portallardan amalga oshgan bitimlar va bayonnomalardagi barcha takliflarni oladi." },
      { title: "Signallarni hisoblaydi", text: "Kam raqobat, narx tushmasligi, doimiy g'olib, doim 2-o'rindagi ishtirokchi, bir xil texnik ball, takliflar orasidagi qisqa vaqt kabi belgilarni tekshiradi." },
      { title: "Ball va daraja beradi", text: "Har bir savdoga 0–100 xavf balli va ikki daraja: qizil (tekshiruvga tavsiya etiladi) yoki yashil. Har bir ball sabablar bilan izohlanadi." },
      { title: "Shartnomadan oldin yo'naltiradi", text: "Qizil savdolar shartnoma imzolanishidan oldin Raqobat qo'mitasi navbatiga va buyurtmachi komissiyasiga tushadi." },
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
      { value: "91 494", label: "etender bitimlari" },
      { value: "81 698", label: "xarid.icppa.uz lotlari" },
      { value: "~650", label: "tahlil qilingan bayonnomalar" },
    ],
    attribution: "Manba: etender.uzex.uz, xarid.icppa.uz. Faqat ochiq e'lon qilingan ma'lumotlar ishlatiladi.",
  },

  model: {
    title: "Model qanday ishlaydi",
    paragraphs: [
      "Hozirgi versiya vaqtinchalik bazaviy model: oshkora qoidalar (skrining signallari) va anomaliya modeli birikmasi. U har bir savdo uchun sabablarni o'zbek tilida ko'rsatadi.",
      "Yakuniy model real, tasdiqlangan kartel holatlari bo'yicha test ko'rsatkichlari (aniqlik va qamrov) asosida tanlanadi. Qizil daraja chegarasi ham shu ko'rsatkichlar bo'yicha belgilanadi.",
      "Natija xavf signali, ayblov emas. Yakuniy qarorni vakolatli organ qabul qiladi.",
    ],
  },

  routing: {
    title: "Signallarni yo'naltirish qoidalari",
    rules: [
      {
        title: "Ishtirokchilar o'rtasida",
        text: "Ishtirokchi va ishtirokchi o'rtasidagi signallar (kam raqobat, g'olib narxni tushirmasligi, doim 2-o'rindagi ishtirokchi, bir xil texnik ball) buyurtmachi komissiyasiga va Raqobat qo'mitasiga ko'rsatiladi.",
      },
      {
        title: "Buyurtmachi–ishtirokchi",
        text: "Buyurtmachi va ishtirokchi o'rtasidagi signallar (doimiy g'olib, takroriy juftlik, g'olibning buyurtmachidagi ulushi) faqat Raqobat qo'mitasiga boradi. Komissiyaga faqat \"qo'shimcha tekshiruv o'tkazilmoqda\" degan xabar ko'rinadi.",
      },
    ],
  },

  privacy: {
    title: "Maxfiylik va huquqiy chegaralar",
    items: [
      "Tizim hech kimni ayblamaydi: faqat \"tekshiruvga tavsiya etiladi\" degan signal beradi.",
      "Yakka tartibdagi tadbirkorlar va jismoniy shaxslar nomlari \"Niqoblash\" rejimida taxallus bilan almashtiriladi.",
      "Komissiya a'zolarining ismlari ko'rsatilmaydi, faqat umumiy son.",
      "Faqat ochiq e'lon qilingan ma'lumotlar ishlatiladi; har bir raqamning manbasi ko'rsatiladi.",
      "Har bir harakat (holat, biriktirish, izoh) harakatlar jurnaliga yoziladi.",
    ],
  },

  team: {
    title: "Jamoa NeoTech",
    members: [
      { name: "Musayev Eldor", role: "Loyiha rahbari" },
      { name: "Ubaydullayev G'iyosiddin", role: "ML muhandisi" },
      { name: "Diyorbek Ibragimov", role: "DevOps" },
    ],
  },

  links: {
    title: "Havolalar",
    items: [{ label: "GitHub repozitoriyasi", url: "https://github.com/diyorbek20037773/risk_for_consumer_projection" }],
  },
};
