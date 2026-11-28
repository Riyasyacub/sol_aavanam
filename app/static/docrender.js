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
    const labelled = (key) => [part(`${fields[key].localLabel}: `), slot(key)];
    const say = (id) => template.text[id];

    // "Rent is Rs. {monthly_rent}/-" -> text parts with the values slotted in.
    const sentence = (id) =>
      say(id).split(/\{(\w+)\}/).map((piece, i) => (i % 2 ? slot(piece) : part(piece)));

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

  return { render, withComputed, depositTooHigh, parseAmount, BLANK };
})();

if (typeof module !== "undefined") module.exports = DocRender;
