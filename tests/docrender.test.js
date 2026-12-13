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
});
