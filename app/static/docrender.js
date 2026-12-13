"use strict";

// Turns a template plus field values into a list of pieces to display.
// Pure logic, no page access. Each line is a list of { text, blank } parts.
const DocRender = (() => {
  const BLANK = "__________";

  // "20,000" -> 20000. Returns null for anything that is not a plain number.
  function parseAmount(value) {
    const plain = String(value ?? "").replace(/[,\s]/g, "").replace(/\/-$/, "");
    return /^\d+$/.test(plain) ? Number(plain) : null;
  }

  const ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
  ];
  const TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"];

  function twoDigits(n) {
    if (n < 20) return ONES[n];
    const unit = n % 10;
    return TENS[Math.floor(n / 10)] + (unit ? `-${ONES[unit]}` : "");
  }

  function underThousand(n) {
    const hundreds = Math.floor(n / 100);
    const rest = n % 100;
    const parts = [];
    if (hundreds) parts.push(`${ONES[hundreds]} Hundred`);
    if (rest) parts.push(twoDigits(rest));
    return parts.join(" ");
  }

  // Indian numbering system (Crore, Lakh, Thousand) for Rupee amounts.
  function amountInWords(value) {
    const num = parseAmount(value);
    if (num === null || num >= 1e11) return null;
    if (num === 0) return "Rupees Zero only";
    const scales = [
      [1e7, "Crore"],
      [1e5, "Lakh"],
      [1e3, "Thousand"],
    ];
    let rest = num;
    const parts = [];
    for (const [unit, label] of scales) {
      if (rest >= unit) {
        const count = Math.floor(rest / unit);
        parts.push(`${count >= 100 ? underThousand(count) : twoDigits(count)} ${label}`);
        rest %= unit;
      }
    }
    if (rest > 0) parts.push(underThousand(rest));
    return `Rupees ${parts.join(" ")} only`;
  }

  // Fills in values the app calculates itself, such as the sale balance.
  function withComputed(template, values) {
    const result = { ...values };
    for (const field of template.fields) {
      if (!field.computed) continue;
      const [total, paid] = field.computed.map((key) => parseAmount(values[key]));
      result[field.key] =
        total !== null && paid !== null && total >= paid ? String(total - paid) : "";
    }
    return result;
  }

  // A rental deposit above three months' rent deserves a warning.
  function depositTooHigh(template, values) {
    if (template.id !== "rental") return false;
    const rent = parseAmount(values.monthly_rent);
    const advance = parseAmount(values.advance_amount);
    return rent !== null && advance !== null && advance > rent * 3;
  }

  function render(template, rawValues, clausesOn = {}) {
    const values = withComputed(template, rawValues);
    const fields = Object.fromEntries(template.fields.map((f) => [f.key, f]));
    const valueOf = (key) => String(values[key] ?? "").trim();
    const part = (text, blank = false) => ({ text, blank });
    const slot = (key) => (valueOf(key) ? part(valueOf(key)) : part(BLANK, true));
    // An empty optional field is left out; an empty required one stays blank.
    const shown = (key) => valueOf(key) !== "" || fields[key].required;
    const labelled = (key) => {
      const parts = [part(`${fields[key].localLabel}: `), slot(key)];
      const words = fields[key]?.type === "amount" && valueOf(key) ? amountInWords(valueOf(key)) : null;
      if (words) parts.push(part(` (${words})`));
      return parts;
    };
    const say = (id) => template.text[id];

    // "Rent is Rs. {monthly_rent}/-" -> text parts with values (and amount words) slotted in.
    const sentence = (id) => {
      const tokens = say(id).split(/\{(\w+)\}/);
      const parts = [];
      for (let i = 0; i < tokens.length; i++) {
        if (i % 2 === 0) {
          if (tokens[i]) parts.push(part(tokens[i]));
          continue;
        }
        const key = tokens[i];
        parts.push(slot(key));
        const words = fields[key]?.type === "amount" && valueOf(key) ? amountInWords(valueOf(key)) : null;
        if (words) {
          const next = tokens[i + 1] ?? "";
          if (next.startsWith("/-")) {
            parts.push(part("/-"));
            tokens[i + 1] = next.slice(2);
          }
          parts.push(part(` (${words})`));
        }
      }
      return parts;
    };

    const pieces = [];
    const add = (kind, lines, heading) => pieces.push({ kind, lines, heading });

    for (const block of template.blocks) {
      switch (block.type) {
        case "title":
          add("title", [[part(say(block.text))]]);
          break;
        case "p":
          add("p", [sentence(block.text)]);
          break;
        case "body":
          if (shown(block.key)) add("p", [[slot(block.key)]]);
          break;
        case "subject": {
          const subject = block.key ? [slot(block.key)] : sentence(block.text);
          add("subject", [[part(`${say("common.subject")}: `), ...subject]]);
          break;
        }
        case "fields": {
          const lines = block.keys.filter(shown).map(labelled);
          if (block.first) lines.unshift([part(say(block.first))]);
          if (lines.length) add("fields", lines, block.heading && say(block.heading));
          break;
        }
        case "clauses": {
          const lines = block.items
            .filter((c) => !c.when || valueOf(c.when))
            .filter((c) => !c.optIn || clausesOn[c.optIn])
            .map((c) => sentence(c.text));
          add("clauses", lines);
          break;
        }
        case "signatures":
          for (const [roleId, nameKey] of block.parties) {
            add("signature", [
              [part(`${say("common.signature")}: ${BLANK}`)],
              [part("("), slot(nameKey), part(")")],
            ], say(roleId));
          }
          break;
        case "witnesses":
          block.people.forEach(([nameKey, addressKey], i) => {
            const lines = [[part(`${i + 1}. `), slot(nameKey)]];
            if (valueOf(addressKey)) lines.push([slot(addressKey)]);
            lines.push([part(`${say("common.signature")}: ${BLANK}`)]);
            add("signature", lines, i === 0 ? say("common.witnesses") : undefined);
          });
          break;
        case "closing":
          add("closing", [
            [part(say(block.text))],
            [part(`(${say("common.signature")})`)],
            [slot(block.name)],
          ]);
          break;
        default:
          throw new Error(`Unknown block type: ${block.type}`);
      }
    }
    return pieces;
  }

  function toSpeechText(pieces, blankWord = "blank") {
    let clauseNumber = 0;
    const paragraphs = [];
    for (const piece of pieces) {
      if (piece.heading) paragraphs.push(piece.heading);
      for (const parts of piece.lines) {
        const prefix = piece.kind === "clauses" ? `${++clauseNumber}. ` : "";
        const lineText = parts.map((part) => {
          if (part.blank) return blankWord;
          return part.text.replace(/_+/g, blankWord);
        }).join("").trim();
        if (lineText) paragraphs.push(`${prefix}${lineText}`);
      }
    }
    return paragraphs.join("\n");
  }

  return { render, toSpeechText, withComputed, depositTooHigh, parseAmount, amountInWords, BLANK };
})();

if (typeof module !== "undefined") module.exports = DocRender;
