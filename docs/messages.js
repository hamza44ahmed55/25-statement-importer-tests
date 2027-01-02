// Every reason the page can show, in both languages.
//
// The English rendering is the sentence the Python tool prints, word for word, so
// the page and the command line cannot drift apart. The Arabic one is written for
// the person reading the page; identifiers and values (a column name, an amount, a
// date) stay as they came from the file.

const MESSAGES = {
  "amount-empty": {
    en: () => "the amount is empty",
    ar: () => "المبلغ فاضي",
  },
  "amount-many-dots": {
    en: (p) => `${p.text} has more than one decimal point`,
    ar: (p) => `${p.text} فيه أكتر من علامة عشرية`,
  },
  "amount-not-a-number": {
    en: (p) => `${p.text} is not an amount`,
    ar: (p) => `${p.text} مش مبلغ`,
  },
  "amount-decimals": {
    en: (p) => `${p.text} has ${p.places} decimal places; a statement is written to two`,
    ar: (p) => `${p.text} فيه ${p.places} أرقام عشرية، والكشف بيتكتب برقمين`,
  },
  "date-empty": {
    en: () => "the date is empty",
    ar: () => "التاريخ فاضي",
  },
  "date-two-numbers": {
    en: (p) => `${p.text} has two numbers above 12, so neither can be the month`,
    ar: (p) => `${p.text} فيه رقمين أكبر من 12، فمفيش واحد فيهم يبقى الشهر`,
  },
  "date-ambiguous": {
    en: (p) =>
      `${p.text} could be the ${p.first} of month ${p.second} or the ${p.second} of month ${p.first}; say which order the file uses`,
    ar: (p) => `${p.text} ينفع يكون ${p.first} من الشهر ${p.second} أو ${p.second} من الشهر ${p.first}، فقول الملف ماشي بأي ترتيب`,
  },
  "date-unreadable": {
    en: (p) => `${p.text} is not a date this can read`,
    ar: (p) => `${p.text} تاريخ مش مقروء`,
  },
  "date-not-real": {
    en: (p) => `${p.text} is not a real date`,
    ar: (p) => `${p.text} تاريخ مش موجود في التقويم`,
  },
  "file-empty": {
    en: () => "the file is empty",
    ar: () => "الملف فاضي",
  },
  "no-date-column": {
    en: (p) => `no date column; the columns are ${p.columns}`,
    ar: (p) => `مفيش عمود تاريخ، والأعمدة اللي لقيتها: ${p.columns}`,
  },
  "no-amount-column": {
    en: (p) => `no amount, debit or credit column; the columns are ${p.columns}`,
    ar: (p) => `مفيش عمود مبلغ ولا مدين ولا دائن، والأعمدة اللي لقيتها: ${p.columns}`,
  },
  "row-too-narrow": {
    en: (p) => `the row has ${p.cells} cells and the widest column needs ${p.needs}`,
    ar: (p) => `الصف فيه ${p.cells} خلية وأوسع عمود محتاج ${p.needs}`,
  },
  "both-debit-and-credit": {
    en: () => "the row has both a debit and a credit",
    ar: () => "الصف فيه مدين ودائن مع بعض",
  },
  "neither-debit-nor-credit": {
    en: () => "the row has neither a debit nor a credit",
    ar: () => "الصف مفيهوش مدين ولا دائن",
  },
  "balance-wrapped": {
    en: (p) => `the balance: ${explain(p.inner.code, p.inner.params, "en")}`,
    ar: (p) => `الرصيد: ${explain(p.inner.code, p.inner.params, "ar")}`,
  },
  "balance-mismatch": {
    en: (p) =>
      `the running balance does not add up: ${p.previous} plus ${p.amount} is not ${p.balance}` +
      (p.repeats === undefined ? "" : `, and this row repeats line ${p.repeats}`),
    ar: (p) =>
      `الرصيد مش ماشي: ${p.previous} زائد ${p.amount} مش ${p.balance}` +
      (p.repeats === undefined ? "" : `، والصف ده بيكرر السطر ${p.repeats}`),
  },
};

export function explain(code, params, lang) {
  const entry = MESSAGES[code];
  if (!entry) return "";
  return (entry[lang] || entry.en)(params || {});
}

export function knownCodes() {
  return Object.keys(MESSAGES);
}
