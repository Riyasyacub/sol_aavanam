"use strict";

const { describe, it } = require("node:test");
const assert = require("node:assert/strict");

const FollowUp = require("../app/static/followup.js");

describe("FollowUp.questionKey", () => {
  it("uses the group key when multiple fields are missing", () => {
    assert.equal(
      FollowUp.questionKey({ id: "period", fields: ["start_date", "term_months"] }),
      "ask_period",
    );
  });

  it("uses the field key when only one field in a group is missing", () => {
    assert.equal(
      FollowUp.questionKey({ id: "money", fields: ["advance_amount"] }),
      "ask_advance_amount",
    );
  });

  it("returns null when there is no question", () => {
    assert.equal(FollowUp.questionKey(null), null);
  });
});

describe("FollowUp.understoodItems", () => {
  it("lists answered fields and newly calculated end_date", () => {
    const question = { id: "period", fields: ["start_date", "term_months"] };
    const prev = { monthly_rent: "8000" };
    const next = {
      monthly_rent: "8000",
      start_date: "01-01-2027",
      term_months: "11",
      end_date: "30-11-2027",
    };

    assert.deepEqual(FollowUp.understoodItems(question, prev, next), [
      { key: "start_date", value: "01-01-2027", computed: false },
      { key: "term_months", value: "11", computed: false },
      { key: "end_date", value: "30-11-2027", computed: true },
    ]);
  });

  it("returns empty when nothing was extracted for the asked fields", () => {
    const question = { id: "witnesses", fields: ["witness1_name", "witness2_name"] };
    const prev = { monthly_rent: "8000" };
    const next = { monthly_rent: "8000" };

    assert.deepEqual(FollowUp.understoodItems(question, prev, next), []);
  });

  it("does not repeat end_date if it was already filled before", () => {
    const question = { id: "period", fields: ["start_date", "term_months"] };
    const prev = { end_date: "30-11-2027" };
    const next = {
      start_date: "01-01-2027",
      term_months: "11",
      end_date: "30-11-2027",
    };

    assert.deepEqual(FollowUp.understoodItems(question, prev, next), [
      { key: "start_date", value: "01-01-2027", computed: false },
      { key: "term_months", value: "11", computed: false },
    ]);
  });
});

describe("FollowUp.mergeValues", () => {
  it("merges new values and deduplicates check keys without dropping old values", () => {
    const merged = FollowUp.mergeValues(
      { monthly_rent: "8000", owner_name: "Murugan" },
      ["owner_name"],
      { monthly_rent: "8000", start_date: "01-01-2027", end_date: "30-11-2027" },
      ["owner_name", "end_date"],
    );

    assert.deepEqual(merged, {
      values: {
        monthly_rent: "8000",
        owner_name: "Murugan",
        start_date: "01-01-2027",
        end_date: "30-11-2027",
      },
      check: ["owner_name", "end_date"],
    });
  });
});

describe("FollowUp.matchesDraft", () => {
  const session = { type: "rental", language: "ta", sourceText: "rent 8000" };

  it("matches when confirmed draft and chosen type match", () => {
    assert.equal(
      FollowUp.matchesDraft(session, "rental", {
        confirmed: true,
        language: "ta",
        text: "rent 8000",
      }),
      true,
    );
  });

  it("does not match when unconfirmed or transcript or type changed", () => {
    assert.equal(
      FollowUp.matchesDraft(session, "rental", {
        confirmed: false,
        language: "ta",
        text: "rent 8000",
      }),
      false,
    );
    assert.equal(
      FollowUp.matchesDraft(session, "police", {
        confirmed: true,
        language: "ta",
        text: "rent 8000",
      }),
      false,
    );
    assert.equal(
      FollowUp.matchesDraft(session, "rental", {
        confirmed: true,
        language: "ta",
        text: "rent 9000",
      }),
      false,
    );
  });
});

describe("FollowUp.requiredProgress", () => {
  const fields = [
    { key: "owner_name", required: true },
    { key: "tenant_name", required: true },
    { key: "owner_age", required: false },
    { key: "monthly_rent", required: true },
  ];

  it("counts filled and missing required fields, ignoring optional fields", () => {
    const progress = FollowUp.requiredProgress(fields, {
      owner_name: "Murugan",
      owner_age: "45",
      monthly_rent: "   ",
    });

    assert.deepEqual(progress, { filled: 1, total: 3, missing: 2 });
  });
});

describe("FollowUp.chatPhase", () => {
  it("asks for a template when none is chosen", () => {
    assert.equal(
      FollowUp.chatPhase({ choice: null, confirmed: false }),
      "choose_template",
    );
  });

  it("prompts for voice when template is chosen and unconfirmed", () => {
    assert.equal(
      FollowUp.chatPhase({ choice: "rental", confirmed: false }),
      "speak",
    );
  });

  it("shows grammar review when open", () => {
    assert.equal(
      FollowUp.chatPhase({ choice: "rental", confirmed: false, reviewing: true }),
      "review",
    );
  });

  it("shows extracting while initial session request is in flight", () => {
    assert.equal(
      FollowUp.chatPhase({ choice: "rental", confirmed: true, starting: true }),
      "extracting",
    );
  });

  it("shows followup when a question is active or awaiting continue", () => {
    assert.equal(
      FollowUp.chatPhase({
        choice: "rental",
        confirmed: true,
        session: { question: { id: "money", fields: ["monthly_rent"] } },
      }),
      "followup",
    );
    assert.equal(
      FollowUp.chatPhase({
        choice: "rental",
        confirmed: true,
        session: { question: null, awaitingContinue: true },
      }),
      "done",
    );
  });
});

describe("FollowUp.missingAskableFields", () => {
  const fields = [
    { key: "owner_name", required: true },
    { key: "monthly_rent", required: true },
    { key: "balance_amount", required: true, computed: ["sale_price", "advance_amount"] },
    { key: "owner_age", required: false },
  ];

  it("returns unfilled non-computed fields", () => {
    assert.deepEqual(
      FollowUp.missingAskableFields(fields, { owner_name: "Murugan", monthly_rent: "  " }),
      ["monthly_rent", "owner_age"],
    );
  });
});

describe("FollowUp.calculateEndDate", () => {
  it("adds term months minus one day across year end, month end, and leap year", () => {
    assert.equal(FollowUp.calculateEndDate("01-01-2027", "11"), "30-11-2027");
    assert.equal(FollowUp.calculateEndDate("01-03-2027", "11"), "31-01-2028");
    assert.equal(FollowUp.calculateEndDate("31-01-2027", "1"), "27-02-2027");
    assert.equal(FollowUp.calculateEndDate("01-03-2023", "12"), "29-02-2024");
    assert.equal(FollowUp.calculateEndDate("01-03-2024", "12"), "28-02-2025");
  });

  it("returns null for invalid dates or non-numeric months", () => {
    assert.equal(FollowUp.calculateEndDate("January 2027", "11"), null);
    assert.equal(FollowUp.calculateEndDate("32-01-2027", "11"), null);
    assert.equal(FollowUp.calculateEndDate("01-01-2027", "0"), null);
  });
});

describe("FollowUp.applyTurnExtraction", () => {
  const rentalTemplate = {
    id: "rental",
    fields: [
      { key: "owner_name", required: true },
      { key: "start_date", required: true },
      { key: "term_months", required: true },
      { key: "end_date", required: true },
    ],
  };

  it("merges newly extracted fields and calculates end_date across turns", () => {
    const result = FollowUp.applyTurnExtraction(
      rentalTemplate,
      { owner_name: "Murugan", start_date: "01-01-2027" },
      ["owner_name"],
      { term_months: "11" },
      [],
    );

    assert.deepEqual(result.values, {
      owner_name: "Murugan",
      start_date: "01-01-2027",
      term_months: "11",
      end_date: "30-11-2027",
    });
    assert.deepEqual(result.check, ["owner_name", "end_date"]);
    assert.deepEqual(result.added, [
      { key: "term_months", value: "11", computed: false },
      { key: "end_date", value: "30-11-2027", computed: true },
    ]);
  });
});
