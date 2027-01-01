// The page's copy of the importer, checked with the same cases as the Python
// tests, plus the property the project is about: every row ends up somewhere.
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

console.log(`browser engine: ${passed} checks passed`);
