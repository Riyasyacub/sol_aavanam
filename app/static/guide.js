"use strict";

// "What to mention": a checklist for the chosen document, shown beside the
// microphone so the speaker knows what to say and fewer boxes are left blank.
// Each item lists the document fields it covers.
const Guide = (() => {
  const $ = (id) => document.getElementById(id);
  const people = (who, ...extra) => [
    ["name", [`${who}_name`]], ["address", [`${who}_address`]], ...extra];
  const witnesses = ["witnesses", [["twoWitnesses", ["witness1_name", "witness2_name"]]]];
  const signing = (place, date) => ["letter", [["placeDate", [place, date]]]];

  const GUIDES = {
    rental: {
      groups: [
        ["owner", people("owner")],
        ["tenant", people("tenant", ["phone", ["tenant_contact"]])],
        ["property", [["propertyAddress", ["property_address"]], ["homeDetails", ["property_description"]]]],
        ["money", [["rent", ["monthly_rent"]], ["dueDay", ["rent_due_day"]], ["advance", ["advance_amount"]]]],
        ["period", [["months", ["term_months"]], ["startEnd", ["start_date", "end_date"]], ["noticeMonths", ["notice_period_months"]], ["agreementDate", ["agreement_date"]]]],
        witnesses,
      ],
      extras: ["relationAge", "commonCharges", "furniture"],
    },
    police: {
      groups: [
        ["you", people("complainant", ["phone", ["complainant_phone"]])],
        ["station", [["stationName", ["police_station_name"]], ["townDistrict", ["police_station_place"]]]],
        ["incident", [["whatHappened", ["incident_description"]], ["when", ["incident_date"]], ["where", ["incident_place"]]]],
        signing("complaint_place", "complaint_date"),
      ],
      extras: ["otherPerson", "loss", "idNumbers", "witnessNames", "actionWanted"],
    },
    address: {
      groups: [
        ["you", [["name", ["applicant_name"]], ["phone", ["applicant_phone"]], ["accountNumber", ["reference_number"]]]],
        ["sendTo", [["officerTitle", ["recipient_designation"]], ["officeBranch", ["recipient_office_name"]], ["town", ["recipient_office_place"]]]],
        ["addresses", [["oldAddress", ["old_address"]], ["newAddress", ["new_address"]]]],
        ["proof", [["proofType", ["address_proof_type"]]]],
        signing("letter_place", "letter_date"),
      ],
      extras: ["changeReason", "effectiveDate"],
    },
    sale: {
      groups: [
        ["buyer", people("buyer")],
        ["seller", people("seller")],
        ["history", [["howGot", ["title_history"]], ["deedNumberYear", ["parent_deed_number", "parent_deed_year"]]]],
        ["money", [["salePrice", ["sale_price"]], ["advancePaid", ["advance_amount"]], ["marketValue", ["market_value"]], ["completionMonths", ["completion_period_months"]]]],
        ["property", [["districtOffice", ["registration_district", "sub_registrar_office"]], ["villageTaluk", ["property_district", "property_taluk", "property_village"]], ["surveyNumber", ["survey_number"]], ["landArea", ["land_area"]], ["fourSides", ["boundary_north", "boundary_south", "boundary_east", "boundary_west"]]]],
        ["signing", [["agreementDatePlace", ["agreement_date", "execution_place"]]]],
        witnesses,
      ],
      extras: ["relationAge", "doorNumber", "builtArea"],
    },
    petition: {
      groups: [
        ["you", people("petitioner")],
        ["sendTo", [["officerTitle", ["recipient_designation"]], ["officeAddress", ["recipient_office_address"]]]],
        ["problem", [["whatProblem", ["grievance_description"]], ["whatYouWant", ["request_details"]]]],
        signing("petition_place", "petition_date"),
      ],
      extras: ["phone", "surveyNumber", "earlierPetition"],
    },
  };

  let shown; // the document type whose checklist is on screen
  let lastValues = {};

  function itemStatus(keys, values) {
    if (!keys?.length) return "missing";
    const filled = keys.filter(
      (key) => String(values?.[key] ?? "").trim() !== "",
    ).length;
    if (filled === keys.length) return "done";
    return filled > 0 ? "partial" : "missing";
  }

  function applyFilled() {
    const container = $("guide-groups");
    if (!container) return;
    for (const item of container.querySelectorAll("li[data-fields]")) {
      const keys = item.dataset.fields.split(",").filter(Boolean);
      const status = itemStatus(keys, lastValues);
      item.classList.toggle("is-done", status === "done");
      item.classList.toggle("is-partial", status === "partial");
    }
  }

  function markFilled(values = {}) {
    lastValues = values ?? {};
    applyFilled();
  }

  function node(tag, className, ...children) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.append(...children);
    return element;
  }
  // Text that follows the screen language by itself.
  function words(tag, key, className) {
    const element = node(tag, className);
    I18n.setText(element, key);
    return element;
  }

  function customItems(fields) {
    return (fields ?? []).map((f) => ({
      key: f.key,
      label: f.localLabel || f.label || f.key,
    }));
  }

  function render() {
    const type = Documents.chosen();
    const guide = GUIDES[type];
    const customTemplate = !guide && type?.startsWith("custom_")
      ? Documents.getCustomTemplate?.(type)
      : null;
    const hasGuide = Boolean(guide || customTemplate);
    const sidebar = $("guide-sidebar");
    if (sidebar) sidebar.hidden = !hasGuide;
    $("chat-workspace")?.classList.toggle("has-sidebar", hasGuide);
    if (type === shown && !customTemplate) return;
    shown = type;
    $("guide-empty").hidden = hasGuide;
    $("guide-content").hidden = !hasGuide;
    // The microphone shrinks a little to make room for the checklist.
    $("dictation-card").classList.toggle("has-guide", hasGuide);
    if (!hasGuide) return;

    if (guide) {
      $("guide-groups").replaceChildren(...guide.groups.map(([group, items]) =>
        node("section", "guide-group",
          words("h4", `group_${group}`),
          node("ul", "", ...items.map(([item, keys]) => {
            const li = words("li", `say_${item}`);
            li.dataset.fields = keys.join(",");
            return li;
          })))));
      $("guide-extras").replaceChildren(
        ...guide.extras.map((item) => words("li", `say_${item}`)));
      $("guide-extras").closest(".guide-more").hidden = false;
    } else {
      const items = customItems(customTemplate.fields);
      $("guide-groups").replaceChildren(
        node("section", "guide-group",
          node("ul", "", ...items.map(({ key, label }) => {
            const li = node("li", "", label);
            li.dataset.fields = key;
            return li;
          }))));
      $("guide-extras").replaceChildren();
      const more = $("guide-extras").closest(".guide-more");
      if (more) more.hidden = true;
    }
    applyFilled();
  }

  function init() {
    document.addEventListener("choice-changed", render);
    document.addEventListener("language-changed", render);
  }

  return { init, GUIDES, itemStatus, customItems, markFilled };
})();

if (typeof module !== "undefined") module.exports = Guide;
