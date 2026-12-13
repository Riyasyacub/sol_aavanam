"use strict";

const { describe, it } = require("node:test");
const assert = require("node:assert/strict");

const Guide = require("../app/static/guide.js");

describe("Guide.itemStatus", () => {
  it("returns done when every field for the checklist item is filled", () => {
    assert.equal(
      Guide.itemStatus(["start_date", "end_date"], {
        start_date: "01-01-2027",
        end_date: "30-11-2027",
      }),
      "done",
    );
  });

  it("returns partial when only some fields for the item are filled", () => {
    assert.equal(
      Guide.itemStatus(["start_date", "end_date"], {
        start_date: "01-01-2027",
        end_date: "  ",
      }),
      "partial",
    );
  });

  it("returns missing when none of the fields are filled", () => {
    assert.equal(Guide.itemStatus(["monthly_rent"], {}), "missing");
  });
});

describe("Guide.customItems", () => {
  it("builds checklist items from a custom template's fields", () => {
    const items = Guide.customItems([
      { key: "owner_name", label: "Owner name", localLabel: "Owner name" },
      { key: "monthly_rent", label: "Monthly rent", localLabel: "Monthly rent" },
    ]);

    assert.deepEqual(items, [
      { key: "owner_name", label: "Owner name" },
      { key: "monthly_rent", label: "Monthly rent" },
    ]);
  });
});
