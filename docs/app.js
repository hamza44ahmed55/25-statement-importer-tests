import { explain } from "./messages.js";
import { formatPiastres, readStatement, totals } from "./statement.js";

const state = { lang: location.hash === "#en" ? "en" : "ar" };

const SAMPLE = [
  "date,description,amount,balance",
  "2027-01-02,Example Coffee Shop,-12.50,987.50",
  "2027-01-03,Example Salary,5000.00,5987.50",
  "04/01/2027,Example Transfer Out,-250.00,5737.50",
  "2027-01-05,Example Reversal,(12.50),5725.00",
  "2027-01-06,Example ATM Withdrawal,-300.00,5425.00",
  "2027-01-07,Example Broken Row,not-a-number,5425.00",
].join("\n");

const SAMPLE_NEWEST = [
  "date,description,amount,balance",
  "2027-01-05,Example Latest,-25.00,975.00",
  "2027-01-04,Example Middle,-25.00,1000.00",
  "2027-01-03,Example Earliest,1000.00,1025.00",
].join("\n");

const words = {
  ar: {
    title: "قارئ كشف الحساب",
    subtitle: "الصف اللي مش بيتقرأ لازم يتقال: كل صف يا إما بيتسجل، يا إما بيترفض بسبب ورقم سطر.",
    langButton: "EN",
    tryHeading: "جرّب كشف",
    csvLabel: "الصق كشف حساب (CSV)",
    orderLabel: "ترتيب اليوم والشهر",
    rowOrderLabel: "ترتيب الصفوف في الملف",
    rowOrderInfer: "استنتجه من عمود الرصيد",
    rowOrderAsc: "من الأقدم للأحدث",
    rowOrderDesc: "من الأحدث للأقدم",
    exOldest: "مثال من الأقدم للأحدث",
    exNewest: "مثال من الأحدث للأقدم",
    readAs: "الملف اتقرأ",
    oldestFirst: "من الأقدم للأحدث",
    newestFirst: "من الأحدث للأقدم",
    thLine: "سطر",
    thDate: "التاريخ",
    thDesc: "البيان",
    thAmount: "المبلغ",
    imported: "صفوف اتسجلت",
    refused: "صفوف اترفضت",
    blank: "سطور فاضية",
    net: "الصافي",
    coverHeading: "اللي الغطاء بيقيسه واللي ما بيقيسهوش",
    notes: [
      ["التغطية بتعد السطور اللي اشتغلت.", "في المجلد demo فيه قارئ متعمد إنه يضيّع أي صف من غير بيان، ومعه اختبارين بيغطوه 100% سطور و100% فروع. شغّل python3 demo/run_demo.py وهتشوف الرقم 100% وبعده صف ضايع. الغطاء بيقول أي سطر اشتغل، مش أي صف اتعالج."],
      ["عشان كده كل صف له نهاية.", "القارئ الحقيقي مش بيعمل continue وخلاص: كل صف إما صف مسجل، أو مشكلة برقم سطرها وسببها. الاختبار بيتأكد إن مجموع المسجل والمرفوض والسطور الفاضية بيساوي عدد الصفوف في الملف."],
      ["التوازن بيمسك الغلط اللي الأرقام لوحدها ما بتمسكوش.", "لو الكشف فيه عمود رصيد، الصفحة بتعرف الملف رايح من الأقدم للأحدث ولا من الأحدث للأقدم من أول زوج صفوف مش بيشتغل غير باتجاه واحد، وبعدها كل صف لازم يكون الرصيد اللي قبله زائد المبلغ في الاتجاه ده. أول صف مش مظبوط بيترفض برقمه، والصف اللي بعده بيتقاس بالرصيد اللي هو مكتوب فيه، مش بسكوت."],
      ["والغطاء نفسه مكتوب هنا.", "tinycover/ بيقيس السطور والفروع بـ ast و sys.settrace من غير أي مكتبة برة، عشان الرقم يبقى حاجة تقدر تجادلها."],
    ],
    source: "البيانات في الصفحة أمثلة مصطنعة: أسماء وأرقام من تأليفنا، مفيش كشف حقيقي. الصفحة مش بتبعت أي حاجة لأي مكان.",
  },
  en: {
    title: "Statement importer",
    subtitle: "A row that is not read has to be said out loud: every row is either imported, or refused with its line and the reason.",
    langButton: "العربية",
    tryHeading: "Try a statement",
    csvLabel: "Paste a statement (CSV)",
    orderLabel: "Day and month order",
    rowOrderLabel: "Row order in the file",
    rowOrderInfer: "work it out from the balance column",
    rowOrderAsc: "oldest first",
    rowOrderDesc: "newest first",
    exOldest: "oldest-first example",
    exNewest: "newest-first example",
    readAs: "file read",
    oldestFirst: "oldest first",
    newestFirst: "newest first",
    thLine: "Line",
    thDate: "Date",
    thDesc: "Description",
    thAmount: "Amount",
    imported: "rows imported",
    refused: "rows refused",
    blank: "blank lines",
    net: "net",
    coverHeading: "What coverage measures, and what it does not",
    notes: [
      ["Coverage counts the lines that ran.", "In demo/ there is an importer built to lose any row with no description, with two tests that cover it 100% by line and 100% by branch. Run python3 demo/run_demo.py: it prints 100% and then a lost row. Coverage says which lines ran, not which rows were handled."],
      ["So every row has an ending.", "The real importer never just continues: a row is either imported, or a problem with its line number and its reason. A test checks that imported plus refused plus blank lines equals the number of rows in the file."],
      ["The running balance catches what the amounts alone do not.", "When the statement has a balance column, the file's own order is settled first, from the first pair of rows that only works one way: oldest first, each row's balance is the one above plus its amount; newest first, it is the one above minus the amount above. Then every row has to fit. The first row that breaks it is refused with its number, and the next row is judged against the balance that row prints, not passed over."],
      ["And the coverage tool is here too.", "tinycover/ measures lines and branches with ast and sys.settrace, no outside library, so the number is something you can argue with."],
    ],
    source: "Every row on this page is a made-up example: invented names and numbers, no real statement. The page sends nothing anywhere.",
  },
};

// A run of Latin text inside an Arabic sentence is a run of its own: bdi keeps it
// left-to-right without letting it drag the sentence around it.
function isolated(text) {
  const fragment = document.createDocumentFragment();
  const pattern = /([A-Za-z_][A-Za-z0-9_.()\/-]*|--[A-Za-z][A-Za-z-]*|==|!=|\d+(?:\.\d+)?)/g;
  const source = String(text ?? "");
  let last = 0;
  for (const match of source.matchAll(pattern)) {
    if (match.index > last) fragment.append(document.createTextNode(source.slice(last, match.index)));
    const run = document.createElement("bdi");
    run.textContent = match[0];
    fragment.append(run);
    last = match.index + match[0].length;
  }
  if (last < source.length) fragment.append(document.createTextNode(source.slice(last)));
  return fragment;
}

function setRich(node, text) {
  node.textContent = "";
  node.append(isolated(text));
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function render() {
  const t = words[state.lang];
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === "ar" ? "rtl" : "ltr";
  document.title = t.title + " · " + (state.lang === "ar" ? "Statement importer" : "قارئ كشف الحساب");
  document.getElementById("title").textContent = t.title;
  document.getElementById("subtitle").textContent = t.subtitle;
  document.getElementById("lang").textContent = t.langButton;
  document.getElementById("try-heading").textContent = t.tryHeading;
  document.getElementById("csv-label").textContent = t.csvLabel;
  document.getElementById("order-label").textContent = t.orderLabel;
  document.getElementById("row-order-label").textContent = t.rowOrderLabel;
  document.getElementById("ex-oldest").textContent = t.exOldest;
  document.getElementById("ex-newest").textContent = t.exNewest;
  const rowOrder = document.getElementById("row-order");
  rowOrder.options[0].textContent = t.rowOrderInfer;
  rowOrder.options[1].textContent = t.rowOrderAsc;
  rowOrder.options[2].textContent = t.rowOrderDesc;
  document.getElementById("th-line").textContent = t.thLine;
  document.getElementById("th-date").textContent = t.thDate;
  document.getElementById("th-desc").textContent = t.thDesc;
  document.getElementById("th-amount").textContent = t.thAmount;
  document.getElementById("cover-heading").textContent = t.coverHeading;
  setRich(document.getElementById("source"), t.source);

  const notes = document.getElementById("notes");
  notes.textContent = "";
  for (const [head, body] of t.notes) {
    const item = el("li");
    const title = el("b");
    title.append(isolated(head));
    item.append(title, document.createTextNode(" "), isolated(body));
    notes.append(item);
  }
  run();
}

function run() {
  const t = words[state.lang];
  const fatal = document.getElementById("fatal");
  const counts = document.getElementById("counts");
  const rows = document.getElementById("rows");
  const problems = document.getElementById("problems");
  fatal.textContent = "";
  counts.textContent = "";
  rows.textContent = "";
  problems.textContent = "";

  const result = readStatement(
    document.getElementById("csv").value,
    document.getElementById("order").value,
    document.getElementById("row-order").value,
  );
  if (!result.ok) {
    setRich(fatal, explain(result.code, result.params, state.lang));
    return;
  }

  const sums = totals(result.imported);
  for (const [label, value] of [
    [t.imported, String(result.imported.length)],
    [t.refused, String(result.problems.length)],
    [t.blank, String(result.blank)],
    [t.net, formatPiastres(sums.net)],
    [t.readAs, result.direction === "desc" ? t.newestFirst : t.oldestFirst],
  ]) {
    const chip = el("span");
    chip.append(document.createTextNode(label + " "), el("b", "num", value));
    counts.append(chip);
  }

  for (const row of result.imported) {
    const tr = el("tr");
    tr.append(
      el("td", "num", String(row.line)),
      el("td", "num", row.iso),
      el("td", "", row.description),
      el("td", "num", formatPiastres(row.piastres)),
    );
    rows.append(tr);
  }

  for (const problem of result.problems) {
    const item = el("li");
    const head = el("div", "head");
    head.append(el("b", "num", "line " + problem.line + ":"));
    const why = el("div", "why");
    why.append(isolated(explain(problem.code, problem.params, state.lang)));
    item.append(head, why);
    problems.append(item);
  }
}

document.getElementById("lang").addEventListener("click", () => {
  state.lang = state.lang === "ar" ? "en" : "ar";
  history.replaceState(null, "", state.lang === "en" ? "#en" : "#");
  render();
  document.getElementById("lang").focus();
});

document.getElementById("csv").addEventListener("input", run);
document.getElementById("order").addEventListener("change", run);
document.getElementById("row-order").addEventListener("change", run);
document.getElementById("ex-oldest").addEventListener("click", () => {
  document.getElementById("csv").value = SAMPLE;
  run();
});
document.getElementById("ex-newest").addEventListener("click", () => {
  document.getElementById("csv").value = SAMPLE_NEWEST;
  run();
});

if (!document.getElementById("csv").value) document.getElementById("csv").value = SAMPLE;
render();
