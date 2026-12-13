"use strict";

const { describe, it } = require("node:test");
const assert = require("node:assert/strict");

const DocRender = require("../app/static/docrender.js");

describe("DocRender.amountInWords", () => {
  it("formats Indian rupee amounts using thousands, lakhs, and crores", () => {
    assert.equal(DocRender.amountInWords("0"), "Rupees Zero only");
    assert.equal(DocRender.amountInWords("8000"), "Rupees Eight Thousand only");
    assert.equal(DocRender.amountInWords("30,000/-"), "Rupees Thirty Thousand only");
    assert.equal(DocRender.amountInWords("150000"), "Rupees One Lakh Fifty Thousand only");
    assert.equal(DocRender.amountInWords("2000000"), "Rupees Twenty Lakh only");
    assert.equal(
      DocRender.amountInWords("12500045"),
      "Rupees One Crore Twenty-Five Lakh Forty-Five only",
    );
  });

  it("returns null for non-numeric text", () => {
    assert.equal(DocRender.amountInWords(""), null);
    assert.equal(DocRender.amountInWords("eight thousand"), null);
  });
});

describe("DocRender.render with amount in words", () => {
  it("appends rupee words cleanly after amount placeholders and /- suffix", () => {
    const template = {
      id: "rental",
      fields: [
        { key: "monthly_rent", label: "Monthly rent", localLabel: "மாத வாடகை", type: "amount", required: true },
      ],
      blocks: [
        { type: "p", text: "rental.rent" },
      ],
      text: {
        "rental.rent": "மாத வாடகை ரூ. {monthly_rent}/- ஆகும்.",
      },
    };

    const pieces = DocRender.render(template, { monthly_rent: "8000" });
    const rendered = pieces[0].lines[0].map((part) => part.text).join("");

    assert.equal(rendered, "மாத வாடகை ரூ. 8000/- (Rupees Eight Thousand only) ஆகும்.");
  });

  it("renders a custom_ template created from pasted text", () => {
    const customTemplate = {
      id: "custom_ab12",
      language: "ta",
      name: "Shop rental",
      legal: false,
      optionalClauses: {},
      fields: [
        { key: "owner_name", label: "Owner name", localLabel: "Owner name", type: "name", required: true },
        { key: "monthly_rent", label: "Monthly rent", localLabel: "Monthly rent", type: "amount", required: true },
      ],
      blocks: [
        { type: "title", text: "custom_ab12.title" },
        { type: "p", text: "p1" },
      ],
      text: {
        "custom_ab12.title": "Shop rental",
        p1: "உரிமையாளர் {owner_name}, வாடகை {monthly_rent}.",
        "common.subject": "பொருள்",
      },
    };

    const pieces = DocRender.render(customTemplate, {
      owner_name: "முருகன்",
      monthly_rent: "8000",
    });

    assert.equal(pieces[0].kind, "title");
    assert.equal(pieces[0].lines[0][0].text, "Shop rental");
    assert.equal(
      pieces[1].lines[0].map((p) => p.text).join(""),
      "உரிமையாளர் முருகன், வாடகை 8000 (Rupees Eight Thousand only).",
    );
  });

  it("converts pieces to clean speech text with localized blank word", () => {
    const pieces = [
      { kind: "title", lines: [[{ text: "Rental", blank: false }]] },
      { kind: "clauses", heading: "Terms", lines: [[{ text: "Rent is ", blank: false }, { text: DocRender.BLANK, blank: true }]] },
      { kind: "signature", lines: [[{ text: "Sign: " + DocRender.BLANK, blank: false }]] },
    ];
    assert.equal(
      DocRender.toSpeechText(pieces, "blank"),
      "Rental\nTerms\n1. Rent is blank\nSign: blank",
    );
  });
});
