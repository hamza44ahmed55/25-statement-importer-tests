// The same rules as importer/, in the page, so it runs without the tool.
// Every row ends up either imported or refused with a reason: nothing is dropped
// quietly, which is the whole point of the project.

const ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩";
const PERSIAN = "۰۱۲۳۴۵۶۷۸۹";

const DATE_NAMES = ["date", "value date", "transaction date", "التاريخ"];
const DESCRIPTION_NAMES = ["description", "details", "narrative", "reference", "البيان"];
const AMOUNT_NAMES = ["amount", "value", "المبلغ"];
const DEBIT_NAMES = ["debit", "withdrawal", "مدين"];
const CREDIT_NAMES = ["credit", "deposit", "دائن"];
const BALANCE_NAMES = ["balance", "running balance", "الرصيد"];

export function parseAmount(text) {
  let cleaned = String(text ?? "")
    .replace(/[٠-٩]/g, (c) => String(ARABIC_INDIC.indexOf(c)))
    .replace(/[۰-۹]/g, (c) => String(PERSIAN.indexOf(c)))
    .replace(/\u066b/g, ".")
    .replace(/\u00a0/g, " ")
    .trim();
  if (!cleaned) return { ok: false, reason: "the amount is empty", code: "amount-empty", params: {} };

  let negative = false;
  let upper = cleaned.toUpperCase();
  if (/CR$/.test(upper)) {
    cleaned = cleaned.slice(0, -2).trim();
    upper = cleaned.toUpperCase();
  } else if (/DR$/.test(upper)) {
    cleaned = cleaned.slice(0, -2).trim();
    negative = true;
  }
  if (cleaned.startsWith("(") && cleaned.endsWith(")")) {
    negative = !negative;
    cleaned = cleaned.slice(1, -1).trim();
  }
  if (cleaned.startsWith("-")) {
    negative = !negative;
    cleaned = cleaned.slice(1).trim();
  } else if (cleaned.startsWith("+")) {
    cleaned = cleaned.slice(1).trim();
  }
  cleaned = cleaned.replace(/,/g, "").replace(/ /g, "");
  if (!cleaned) return { ok: false, reason: "the amount is empty", code: "amount-empty", params: {} };
  if ((cleaned.match(/\./g) || []).length > 1) {
    return { ok: false, reason: `${text} has more than one decimal point`, code: "amount-many-dots", params: { text } };
  }
  const [whole, fraction = ""] = cleaned.split(".");
  if ((whole && !/^\d+$/.test(whole)) || (fraction && !/^\d+$/.test(fraction))) {
    return { ok: false, reason: `${text} is not an amount`, code: "amount-not-a-number", params: { text } };
  }
  if (fraction.length > 2) {
    return {
      ok: false,
      reason: `${text} has ${fraction.length} decimal places; a statement is written to two`,
      code: "amount-decimals",
      params: { text, places: fraction.length },
    };
  }
  const piastres = Number(whole || "0") * 100 + Number((fraction || "0").padEnd(2, "0"));
  return { ok: true, piastres: negative ? -piastres : piastres };
}

export function formatPiastres(piastres) {
  const sign = piastres < 0 ? "-" : "";
  const value = Math.abs(piastres);
  const pounds = Math.floor(value / 100);
  return `${sign}${pounds.toLocaleString("en-US")}.${String(value % 100).padStart(2, "0")}`;
}

export function parseDate(text, order) {
  const cleaned = String(text ?? "")
    .replace(/[٠-٩]/g, (c) => String(ARABIC_INDIC.indexOf(c)))
    .replace(/[۰-۹]/g, (c) => String(PERSIAN.indexOf(c)))
    .trim();
  if (!cleaned) return { ok: false, reason: "the date is empty", code: "date-empty", params: {} };

  let match = cleaned.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (match) return check(Number(match[1]), Number(match[2]), Number(match[3]), cleaned);

  match = cleaned.match(/^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$/) || cleaned.match(/^(\d{1,2})[/.](\d{1,2})[/.](\d{2})$/);
  if (match) {
    const first = Number(match[1]);
    const second = Number(match[2]);
    let year = Number(match[3]);
    if (year < 100) year += 2000;
    if (first > 12 && second > 12) {
      return {
        ok: false,
        reason: `${cleaned} has two numbers above 12, so neither can be the month`,
        code: "date-two-numbers",
        params: { text: cleaned },
      };
    }
    if (first > 12) return check(year, second, first, cleaned);
    if (second > 12) return check(year, first, second, cleaned);
    if (first === second) return check(year, first, second, cleaned);
    if (order === "dmy") return check(year, second, first, cleaned);
    if (order === "mdy") return check(year, first, second, cleaned);
    return {
      ok: false,
      reason: `${cleaned} could be the ${first} of month ${second} or the ${second} of month ${first}; say which order the file uses`,
      code: "date-ambiguous",
      params: { text: cleaned, first, second },
    };
  }
  return { ok: false, reason: `${cleaned} is not a date this can read`, code: "date-unreadable", params: { text: cleaned } };
}

function check(year, month, day, original) {
  const when = new Date(Date.UTC(year, month - 1, day));
  if (when.getUTCFullYear() !== year || when.getUTCMonth() !== month - 1 || when.getUTCDate() !== day) {
    return { ok: false, reason: `${original} is not a real date`, code: "date-not-real", params: { text: original } };
  }
  return { ok: true, iso: `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}` };
}

function column(header, names) {
  return header.findIndex((cell) => names.includes(cell.trim().toLowerCase()));
}

export function readStatement(text, order, rowOrder) {
  const lines = String(text ?? "").split(/\r?\n/);
  // A file that ends with a newline has one empty last element, which is not a row.
  if (lines.length && lines[lines.length - 1] === "") lines.pop();
  const rows = lines.map(splitCsv);
  if (!rows.length) return { ok: false, reason: "the file is empty", code: "file-empty", params: {} };

  const header = rows[0].map((cell) => cell.trim());
  const dateAt = column(header, DATE_NAMES);
  const amountAt = column(header, AMOUNT_NAMES);
  const debitAt = column(header, DEBIT_NAMES);
  const creditAt = column(header, CREDIT_NAMES);
  const descriptionAt = column(header, DESCRIPTION_NAMES);
  const balanceAt = column(header, BALANCE_NAMES);

  if (dateAt < 0) {
    return {
      ok: false,
      reason: `no date column; the columns are ${header.join(", ")}`,
      code: "no-date-column",
      params: { columns: header.join(", ") },
    };
  }
  if (amountAt < 0 && debitAt < 0 && creditAt < 0) {
    return {
      ok: false,
      reason: `no amount, debit or credit column; the columns are ${header.join(", ")}`,
      code: "no-amount-column",
      params: { columns: header.join(", ") },
    };
  }

  const widest = Math.max(dateAt, amountAt, debitAt, creditAt, descriptionAt, balanceAt);
  const parsed = [];
  const problems = [];
  const duplicates = [];
  const seen = new Map();
  let blank = 0;

  rows.slice(1).forEach((cells, index) => {
    const line = index + 2;
    if (cells.every((cell) => !cell.trim())) {
      blank += 1;
      return;
    }
    if (cells.length <= widest) {
      problems.push({
        line,
        reason: `the row has ${cells.length} cells and the widest column needs ${widest + 1}`,
        code: "row-too-narrow",
        params: { cells: cells.length, needs: widest + 1 },
      });
      return;
    }
    const when = parseDate(cells[dateAt], order);
    if (!when.ok) {
      problems.push({ line, reason: when.reason, code: when.code, params: when.params });
      return;
    }
    let piastres;
    if (amountAt >= 0) {
      const amount = parseAmount(cells[amountAt]);
      if (!amount.ok) {
        problems.push({ line, reason: amount.reason, code: amount.code, params: amount.params });
        return;
      }
      piastres = amount.piastres;
    } else {
      const debit = debitAt >= 0 ? cells[debitAt].trim() : "";
      const credit = creditAt >= 0 ? cells[creditAt].trim() : "";
      if (debit && credit) {
        problems.push({
          line,
          reason: "the row has both a debit and a credit",
          code: "both-debit-and-credit",
          params: {},
        });
        return;
      }
      if (!debit && !credit) {
        problems.push({
          line,
          reason: "the row has neither a debit nor a credit",
          code: "neither-debit-nor-credit",
          params: {},
        });
        return;
      }
      const amount = parseAmount(debit || credit);
      if (!amount.ok) {
        problems.push({ line, reason: amount.reason, code: amount.code, params: amount.params });
        return;
      }
      piastres = debit ? -amount.piastres : amount.piastres;
    }

    let balance = null;
    if (balanceAt >= 0 && cells[balanceAt].trim()) {
      const parsedBalance = parseAmount(cells[balanceAt]);
      if (!parsedBalance.ok) {
        problems.push({
          line,
          reason: `the balance: ${parsedBalance.reason}`,
          code: "balance-wrapped",
          params: { inner: parsedBalance },
        });
        return;
      }
      balance = parsedBalance.piastres;
    }

    const key = `${when.iso}|${descriptionAt >= 0 ? cells[descriptionAt].trim() : ""}|${piastres}`;
    const repeats = seen.get(key);
    if (repeats === undefined) seen.set(key, line);
    else duplicates.push(line);

    parsed.push({
      line,
      iso: when.iso,
      description: descriptionAt >= 0 ? cells[descriptionAt].trim() : "",
      piastres,
      balance,
      repeats,
    });
  });

  // The balance column always means "the balance after this row". Oldest first,
  // that is the row above plus this row's amount; newest first, it is the row
  // above minus the amount above, so a newest-first file is checked backwards and
  // still reported in the order it was written.
  const direction = rowOrder === "asc" || rowOrder === "desc" ? rowOrder : inferDirection(parsed);
  const walking = direction === "desc" ? parsed.slice().reverse() : parsed.slice();
  const imported = [];
  const refused = problems.slice();
  let previous = null;

  for (const row of walking) {
    if (row.balance !== null && previous !== null) {
      const expected = previous + row.piastres;
      if (row.balance !== expected) {
        let reason = `the running balance does not add up: ${formatPiastres(previous)} plus ${formatPiastres(row.piastres)} is not ${formatPiastres(row.balance)}`;
        if (row.repeats !== undefined) reason += `, and this row repeats line ${row.repeats}`;
        refused.push({
          line: row.line,
          reason,
          code: "balance-mismatch",
          params: {
            previous: formatPiastres(previous),
            amount: formatPiastres(row.piastres),
            balance: formatPiastres(row.balance),
            repeats: row.repeats,
          },
        });
        // One broken row is refused; the next row is judged against the balance
        // this row prints, so a single bad figure does not take the rest with it.
        previous = row.balance;
        continue;
      }
    }
    if (row.balance !== null) previous = row.balance;
    imported.push({
      line: row.line,
      iso: row.iso,
      description: row.description,
      piastres: row.piastres,
      balance: row.balance,
    });
  }

  imported.sort((a, b) => a.line - b.line);
  refused.sort((a, b) => a.line - b.line);
  return { ok: true, imported, problems: refused, duplicates, blank, direction };
}

// Which way the file runs. A zero amount satisfies one of the two readings
// trivially, so it never decides on its own: the first pair that can only be
// read one way settles it.
function inferDirection(rows) {
  let previous = null;
  for (const row of rows) {
    if (row.balance === null) continue;
    if (previous !== null) {
      const oldestFirst = row.piastres !== 0 && row.balance === previous.balance + row.piastres;
      const newestFirst = previous.piastres !== 0 && row.balance === previous.balance - previous.piastres;
      if (oldestFirst && !newestFirst) return "asc";
      if (newestFirst && !oldestFirst) return "desc";
    }
    previous = row;
  }
  return "asc";
}

function splitCsv(line) {
  const cells = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const character = line[index];
    if (quoted) {
      if (character === '"' && line[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (character === '"') quoted = false;
      else cell += character;
    } else if (character === '"') quoted = true;
    else if (character === ",") {
      cells.push(cell);
      cell = "";
    } else cell += character;
  }
  cells.push(cell);
  return cells;
}

export function totals(imported) {
  return imported.reduce(
    (sum, row) => ({
      moneyIn: sum.moneyIn + (row.piastres > 0 ? row.piastres : 0),
      moneyOut: sum.moneyOut + (row.piastres < 0 ? row.piastres : 0),
      net: sum.net + row.piastres,
    }),
    { moneyIn: 0, moneyOut: 0, net: 0 },
  );
}
