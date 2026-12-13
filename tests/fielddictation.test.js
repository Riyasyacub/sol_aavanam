"use strict";

const { describe, it } = require("node:test");
const assert = require("node:assert/strict");

const FieldDictation = require("../app/static/fielddictation.js");

describe("FieldDictation.needsModelFormat", () => {
  it("flags relative/spoken dates and skips already-formatted DD-MM-YYYY", () => {
    assert.equal(FieldDictation.needsModelFormat("date", "நேற்று"), true);
    assert.equal(FieldDictation.needsModelFormat("date", "yesterday"), true);
    assert.equal(FieldDictation.needsModelFormat("date", "13th December"), true);
    assert.equal(FieldDictation.needsModelFormat("date", "12-12-2026"), false);
  });

  it("flags spoken amounts/numbers and skips plain formatted digits", () => {
    assert.equal(FieldDictation.needsModelFormat("amount", "எட்டாயிரம் ரூபாய்"), true);
    assert.equal(FieldDictation.needsModelFormat("amount", "8000"), false);
    assert.equal(FieldDictation.needsModelFormat("number", "ஐந்து"), true);
    assert.equal(FieldDictation.needsModelFormat("number", "112/3"), false);
    assert.equal(FieldDictation.needsModelFormat("number", "14-A"), false);
  });

  it("does not flag name, text, or long fields", () => {
    assert.equal(FieldDictation.needsModelFormat("name", "முருகன்"), false);
    assert.equal(FieldDictation.needsModelFormat("long", "என் வீட்டு பக்கத்துல"), false);
  });
});
