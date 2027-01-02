// The page's copy of the importer, checked with the same cases as the Python
// tests, plus the property the project is about: every row ends up somewhere.
import { knownCodes, explain } from "../docs/messages.js";
import { formatPiastres, parseAmount, parseDate, readStatement, totals } from "../docs/statement.js";
import fs from "fs";
import path from "path";
import assert from "assert";
import { fileURLToPath } from "url";

const here = path.dirname(fileURLToPath(import.meta.url));
let passed = 0;
function check(name, body) {
  try {
    body();
    passed += 1;
  } catch (error) {
    console.error(`FAIL ${name}`);
    console.error(`  ${error.message}`);
    process.exitCode = 1;
  }
}

const CLEAN = "date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-03,Salary,5000.00,5987.50\n";

check("amounts are read in piastres", () => {
  assert.equal(parseAmount("1,234.56").piastres, 123456);
  assert.equal(parseAmount("(1,234.56)").piastres, -123456);
  assert.equal(parseAmount("1234.56 DR").piastres, -123456);
  assert.equal(parseAmount("١٢٣٤٫٥٦").piastres, 123456);
});

check("three decimal places are refused", () => {
  assert.equal(parseAmount("1.234").ok, false);
});

check("money is written to two places", () => {
  assert.equal(formatPiastres(123456), "1,234.56");
  assert.equal(formatPiastres(-5000), "-50.00");
});

check("dates with a stated order", () => {
  assert.equal(parseDate("04/03/2027", "dmy").iso, "2027-03-04");
  assert.equal(parseDate("04/03/2027", "mdy").iso, "2027-04-03");
  assert.equal(parseDate("25/03/2027").iso, "2027-03-25");
});

check("an ambiguous date is refused, not guessed", () => {
  const result = parseDate("03/04/2027");
  assert.equal(result.ok, false);
  assert.ok(result.reason.includes("could be"));
});

check("a clean statement is read", () => {
  const result = readStatement(CLEAN, "dmy");
  assert.ok(result.ok);
  assert.equal(result.imported.length, 2);
  assert.equal(result.problems.length, 0);
  assert.deepEqual(totals(result.imported), { moneyIn: 500000, moneyOut: -1250, net: 498750 });
});

check("a bad row is refused with its line and its reason", () => {
  const result = readStatement(CLEAN + "not-a-date,Thing,10,5997.50\n", "dmy");
  assert.equal(result.problems[0].line, 4);
  assert.ok(result.problems[0].reason.includes("not a date"));
});

check("a running balance that does not add up is refused", () => {
  const result = readStatement("date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-03,Tea,-12.50,900.00\n", "dmy");
  assert.equal(result.imported.length, 1);
  assert.ok(result.problems[0].reason.includes("running balance"));
});

check("a file with no date column is refused with its columns", () => {
  const result = readStatement("description,amount\nCoffee,-12.50\n", "dmy");
  assert.equal(result.ok, false);
  assert.ok(result.reason.includes("no date column"));
});

check("every row ends up imported, refused or counted as blank", () => {
  const text = CLEAN + "not-a-date,Thing,10,1\n2027-01-04,Thing,ten,1\n\n,\n";
  const result = readStatement(text, "dmy");
  const rowsInFile = text.split("\n").length - 1 - 1; // minus header and the empty last line
  assert.equal(result.imported.length + result.problems.length + result.blank, rowsInFile);
});

check("the page's rules cover the same columns as the tool", () => {
  const python = fs.readFileSync(path.join(here, "..", "importer", "statement.py"), "utf8");
  for (const name of ["date", "description", "amount", "debit", "credit", "balance"]) {
    assert.ok(python.toUpperCase().includes(name.toUpperCase()), `${name} missing from statement.py`);
  }
});

const NEWEST = "date,description,amount,balance\n2027-01-05,Latest,-25.00,975.00\n2027-01-04,Middle,-25.00,1000.00\n2027-01-03,Earliest,1000.00,1025.00\n";

check("a newest-first statement is read in its own direction", () => {
  const result = readStatement(NEWEST, "dmy");
  assert.equal(result.direction, "desc");
  assert.equal(result.imported.length, 3, result.problems.map((p) => p.reason).join("; "));
  assert.equal(result.problems.length, 0);
});

check("a real break is still caught in each direction", () => {
  const oldest = readStatement("date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-03,Tea,-12.50,900.00\n", "dmy");
  assert.equal(oldest.direction, "asc");
  assert.equal(oldest.imported.length, 1);
  assert.ok(oldest.problems[0].reason.includes("running balance"));

  const newest = readStatement("date,description,amount,balance\n2027-01-05,Latest,-25.00,975.00\n2027-01-04,Middle,-25.00,1000.00\n2027-01-03,Broken,1000.00,900.00\n", "dmy");
  assert.equal(newest.direction, "desc");
  assert.equal(newest.imported.length, 2);
  assert.ok(newest.problems[0].reason.includes("running balance"));
});

check("the row order can be stated instead of inferred", () => {
  assert.equal(readStatement(NEWEST, "dmy", "desc").imported.length, 3);
  assert.equal(readStatement(NEWEST, "dmy", "asc").imported.length, 1);
});

check("a zero amount does not decide the direction", () => {
  const text = "date,description,amount,balance\n2027-01-05,Latest,-25.00,1000.00\n2027-01-04,No change,0.00,1025.00\n2027-01-03,Earliest,1000.00,1025.00\n";
  const result = readStatement(text, "dmy");
  assert.equal(result.direction, "desc");
  assert.equal(result.imported.length, 3, result.problems.map((p) => p.reason).join("; "));
});

check("both example files behave as the README says", () => {
  const oldest = readStatement(fs.readFileSync(path.join(here, "..", "examples", "statement-synthetic.csv"), "utf8"), "dmy");
  assert.equal(oldest.direction, "asc");
  assert.equal(oldest.imported.length, 5);
  assert.equal(oldest.problems.length, 1);

  const newest = readStatement(fs.readFileSync(path.join(here, "..", "examples", "statement-newest-first.csv"), "utf8"), "dmy");
  assert.equal(newest.direction, "desc");
  assert.equal(newest.imported.length, 3);
  assert.equal(newest.problems.length, 0);
});

// One input per message the page can show, so every reason is exercised in both
// languages and the English one is checked against the tool's own wording.
const CASES = {
  "amount-empty": "date,description,amount\n2027-01-02,Coffee,\n",
  "amount-many-dots": "date,description,amount\n2027-01-02,Coffee,1.2.3\n",
  "amount-not-a-number": "date,description,amount\n2027-01-02,Coffee,abc\n",
  "amount-decimals": "date,description,amount\n2027-01-02,Coffee,1.234\n",
  "date-empty": "date,description,amount\n,Coffee,10\n",
  "date-two-numbers": "date,description,amount\n13/14/2027,Coffee,10\n",
  "date-ambiguous": "date,description,amount\n03/04/2027,Coffee,10\n",
  "date-unreadable": "date,description,amount\nyesterday,Coffee,10\n",
  "date-not-real": "date,description,amount\n31/02/2027,Coffee,10\n",
  "row-too-narrow": "date,description,amount\n2027-01-02,Coffee\n",
  "both-debit-and-credit": "date,description,debit,credit\n2027-01-02,Coffee,10,10\n",
  "neither-debit-nor-credit": "date,description,debit,credit\n2027-01-02,Coffee,,\n",
  "balance-wrapped": "date,description,amount,balance\n2027-01-02,Coffee,10,abc\n",
  "balance-mismatch": "date,description,amount,balance\n2027-01-02,Coffee,10,1000.00\n2027-01-03,Tea,10,500.00\n",
};

const FILES = {
  "file-empty": "",
  "no-date-column": "description,amount\nCoffee,10\n",
  "no-amount-column": "date,description\n2027-01-02,Coffee\n",
};

// A stated order would settle 03/04/2027, and this case is about not stating one.
const NO_ORDER = new Set(["date-ambiguous"]);

function firstProblem(text, order = "dmy") {
  const result = readStatement(text, order === null ? undefined : order);
  if (result.ok) return result.problems[0];
  return { code: result.code, params: result.params, reason: result.reason };
}

function problemFor(code, text) {
  const problem = firstProblem(text, NO_ORDER.has(code) ? null : "dmy");
  assert.ok(problem, `${code} produced no problem at all`);
  return problem;
}

check("every message the page can show is in the catalogue", () => {
  const codes = new Set(knownCodes());
  for (const code of Object.keys(CASES).concat(Object.keys(FILES))) {
    assert.ok(codes.has(code), `${code} is missing from messages.js`);
  }
});

check("the English wording matches the tool, message by message", () => {
  for (const [code, text] of Object.entries(CASES)) {
    const problem = problemFor(code, text);
    assert.equal(problem.code, code, `${code}: got ${problem.code}`);
    assert.equal(explain(code, problem.params, "en"), problem.reason, code);
  }
  for (const [code, text] of Object.entries(FILES)) {
    const problem = problemFor(code, text);
    assert.equal(problem.code, code, `${code}: got ${problem.code}`);
    assert.equal(explain(code, problem.params, "en"), problem.reason, code);
  }
});

check("every message has an Arabic rendering that is Arabic and not the English one", () => {
  const arabic = /[\u0600-\u06FF]/;
  const all = Object.entries(CASES).concat(Object.entries(FILES));
  for (const [code, text] of all) {
    const problem = problemFor(code, text);
    const rendered = explain(code, problem.params, "ar");
    assert.ok(rendered.length > 0, `${code} has no Arabic`);
    assert.ok(arabic.test(rendered), `${code} is not Arabic: ${rendered}`);
    assert.notEqual(rendered, problem.reason, `${code} was not translated`);
  }
});

check("the Arabic keeps the value that came from the file", () => {
  const problem = firstProblem(CASES["amount-not-a-number"], "dmy");
  assert.ok(explain(problem.code, problem.params, "ar").includes("abc"));
  const mismatch = firstProblem(CASES["balance-mismatch"], "dmy");
  const arabic = explain(mismatch.code, mismatch.params, "ar");
  assert.ok(arabic.includes("500.00") && arabic.includes("10.00"), arabic);
});

console.log(`browser engine: ${passed} checks passed`);
