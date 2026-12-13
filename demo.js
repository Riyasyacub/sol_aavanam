// Self-contained interactive prototype simulator + optional live FastAPI backend connector

const SCENARIOS = {
  rental_ta: {
    label: "Tamil — House Rental Agreement (Second Turn Demo)",
    language: "ta",
    docTitle: "வீட்டு வாடகை ஒப்பந்தப் பத்திரம்",
    transcript:
      "நான் முருகன், சென்னையில் வசிக்கிறேன். செல்வம் என்பவருக்கு கதவு எண் 22, காந்தி தெருவில் உள்ள என் வீட்டை மாத வாடகை 8000 ரூபாய்க்கும், முன்பணம் 30000 ரூபாய்க்கும் வாடகைக்கு விடுகிறேன். ஒவ்வொரு மாதமும் 5 ஆம் தேதிக்குள் வாடகை தர வேண்டும். 2 மாத முன்னறிவிப்பு.",
    translation:
      "Meaning: I am Murugan, living in Chennai. I am renting my house at Door No. 22, Gandhi Street to Selvam for ₹8,000 monthly rent and ₹30,000 advance. Rent is due by the 5th of every month. 2 months notice.",
    initialValues: {
      owner_name: "முருகன்",
      owner_address: "சென்னை",
      tenant_name: "செல்வம்",
      property_address: "கதவு எண் 22, காந்தி தெரு",
      monthly_rent: "8000",
      advance_amount: "30000",
      rent_due_day: "5",
      notice_period_months: "2",
    },
    checkFlags: {
      owner_address: {
        reason: "Normalized place suffix ('சென்னையில்' -> 'சென்னை')",
        source: "நான் முருகன், சென்னையில் வசிக்கிறேன்.",
      },
      monthly_rent: {
        reason: "Amount verified + words appended",
        source: "மாத வாடகை 8000 ரூபாய்க்கும், முன்பணம் 30000 ரூபாய்க்கும்",
      },
    },
    questions: [
      {
        id: "period",
        prompt: "இன்னும் சொல்ல வேண்டியது: தொடக்கத் தேதி, எத்தனை மாதங்கள்",
        promptEn: "Still to mention: start date, number of months",
        quickReplyLabel: "Speak: 'அடுத்த மாதம் 1 ஆம் தேதி முதல் 11 மாதங்களுக்கு'",
        quickReplyText: "அடுத்த மாதம் 1 ஆம் தேதி முதல் 11 மாதங்களுக்கு",
        apply: () => ({
          start_date: "01-01-2027",
          term_months: "11",
          end_date: "30-11-2027",
        }),
        newChecks: {
          start_date: {
            reason: "Relative date resolved against IST ('next month 1st' -> 01-01-2027)",
            source: "அடுத்த மாதம் 1 ஆம் தேதி முதல் 11 மாதங்களுக்கு",
          },
          end_date: {
            reason: "Auto-computed in code: start_date + 11 months - 1 day",
            source: "Computed deterministically (app/static/followup.js)",
          },
        },
      },
      {
        id: "witnesses",
        prompt: "இன்னும் சொல்ல வேண்டியது: இரண்டு சாட்சிகளின் பெயர்கள்",
        promptEn: "Still to mention: names of the two witnesses",
        quickReplyLabel: "Speak: 'சாட்சிகள் ரவி மற்றும் கார்த்திக்'",
        quickReplyText: "சாட்சிகள் ரவி மற்றும் கார்த்திக்",
        apply: () => ({
          witness1_name: "ரவி",
          witness2_name: "கார்த்திக்",
        }),
        newChecks: {},
      },
    ],
    renderHtml: (v, mark) => `
      <h3>வீட்டு வாடகை ஒப்பந்தப் பத்திரம்</h3>
      <p>இந்த வீட்டு வாடகை ஒப்பந்தம் ${mark(v, "start_date", "[தொடக்கத் தேதி]")} அன்று
      ${mark(v, "owner_address", "[ஊர்]")} வசிக்கும் <strong>${mark(v, "owner_name", "[உரிமையாளர்]")}</strong> (வீட்டு உரிமையாளர்) மற்றும்
      <strong>${mark(v, "tenant_name", "[வாடகைதாரர்]")}</strong> (வாடகைதாரர்) ஆகியோருக்கு இடையே செய்து கொள்ளப்படுகிறது.</p>
      <p>1. <strong>சொத்து விவரம்:</strong> ${mark(v, "property_address", "[முகவரி]")} என்ற முகவரியில் உள்ள வீடு குடியிருப்புக்காக வாடகைக்கு விடப்படுகிறது.</p>
      <p>2. <strong>வாடகை மற்றும் முன்பணம்:</strong> மாத வாடகை ரூ. ${mark(v, "monthly_rent", "[வாடகை]")}/- (எட்டாயிரம் ரூபாய் மட்டும்).
      முன்பணம் ரூ. ${mark(v, "advance_amount", "[முன்பணம்]")}/- (முப்பதாயிரம் ரூபாய் மட்டும்).
      ஒவ்வொரு மாதமும் ${mark(v, "rent_due_day", "[தேதி]")} ஆம் தேதிக்குள் வாடகை செலுத்த வேண்டும்.</p>
      <p>3. <strong>கால அளவு:</strong> இந்த ஒப்பந்தம் ${mark(v, "start_date", "[தொடக்கத் தேதி]")} முதல்
      ${mark(v, "end_date", "[முடிவுத் தேதி]")} வரை ${mark(v, "term_months", "[மாதங்கள்]")} மாதங்களுக்குச் செல்லுபடியாகும்.
      ${mark(v, "notice_period_months", "[மாதங்கள்]")} மாத முன்னறிவிப்புடன் காலி செய்யலாம்.</p>
      <p><strong>சாட்சிகள்:</strong> 1) ${mark(v, "witness1_name", "[சாட்சி 1]")} &nbsp;&nbsp; 2) ${mark(v, "witness2_name", "[சாட்சி 2]")}</p>
    `,
  },

  petition_ta: {
    label: "Tamil — Petition to Tahsildar (Formal Tone Rewrite)",
    language: "ta",
    docTitle: "தாசில்தார் அவர்களுக்குக் கோரிக்கை மனு",
    transcript:
      "என் பெயர் முருகன், முகவரி காந்தி நகர், சென்னை. தாசில்தார் அவர்களுக்கு இன்று எழுதும் மனு. என் வீட்டு பக்கத்துல இருக்க ஸ்கூலுக்கு பக்கத்துலயே ஒரு டாஸ்மாக் கடை இருக்கு. அதனால ஸ்கூல் பசங்க ஒழுங்கா போக முடியல. தயவுசெய்து மாத்தி கொடுங்க.",
    translation:
      "Colloquial Tanglish input ('ஸ்கூல்', 'பக்கத்துல', 'முடியல') is automatically rewritten into formal first-person official Tamil without altering facts.",
    initialValues: {
      petitioner_name: "முருகன்",
      petitioner_address: "காந்தி நகர், சென்னை",
      recipient_designation: "தாசில்தார்",
      petition_date: "13-12-2026",
      subject: "பள்ளிக்கு அருகில் அமைந்துள்ள டாஸ்மாக் கடையை இடமாற்றம் செய்யக் கோருதல்",
      grievance_description:
        "எனது இல்லத்திற்கு அருகிலுள்ள பள்ளிக்கு அருகிலேயே டாஸ்மாக் மதுபானக் கடை அமைந்துள்ளது. இதனால் பள்ளி மாணவர்கள் சிரமமின்றிப் பள்ளிக்குச் செல்ல இயலாத நிலை ஏற்பட்டுள்ளது.",
      request_details:
        "எனவே, பள்ளி மாணவர்களின் நலன் கருதி மேற்படி டாஸ்மாக் கடையை வேறு இடத்திற்கு மாற்ற உரிய நடவடிக்கை எடுக்குமாறு பணிவுடன் கேட்டுக்கொள்கிறேன்.",
    },
    checkFlags: {
      petition_date: {
        reason: "Relative date resolved ('இன்று' / today -> 13-12-2026 IST)",
        source: "தாசில்தார் அவர்களுக்கு இன்று எழுதும் மனு.",
      },
      grievance_description: {
        reason: "Rewritten from colloquial Tanglish into formal written Tamil",
        source: "என் வீட்டு பக்கத்துல இருக்க ஸ்கூலுக்கு பக்கத்துலயே ஒரு டாஸ்மாக் கடை இருக்கு...",
      },
    },
    questions: [],
    renderHtml: (v, mark) => `
      <h3>கோரிக்கை மனு</h3>
      <p><strong>அனுப்புநர்:</strong> ${mark(v, "petitioner_name", "[பெயர்]")}, ${mark(v, "petitioner_address", "[முகவரி]")}<br>
      <strong>பெறுநர்:</strong> உயர்திரு ${mark(v, "recipient_designation", "[பதவி]")} அவர்கள்<br>
      <strong>நாள்:</strong> ${mark(v, "petition_date", "[நாள்]")}</p>
      <p><strong>பொருள்:</strong> ${mark(v, "subject", "[பொருள்]")}</p>
      <p>மதிப்பிற்குரிய ஐயா / அம்மா,</p>
      <p>${mark(v, "grievance_description", "[விவரம்]")}</p>
      <p>${mark(v, "request_details", "[கோரிக்கை]")}</p>
      <p>நன்றி. இங்ஙனம், ${mark(v, "petitioner_name", "[பெயர்]")}</p>
    `,
  },

  police_ta: {
    label: "Tamil — Police Complaint (Compound Number Grounding)",
    language: "ta",
    docTitle: "காவல் நிலையப் புகார் மனு",
    transcript:
      "என் பெயர் செல்வம், வசிப்பிடம் 14-A, பாரதி தெரு, மதுரை. மதுரை நகர காவல் நிலையத்திற்கு நேற்று நடந்த திருட்டு பற்றி புகார் கொடுக்கிறேன். என் வீட்டு வாசல்ல நின்ன என் பைக் காணாம போச்சு. வண்டி நம்பர் TN-58-AB-1234.",
    translation:
      "Preserves compound identifiers (14-A, TN-58-AB-1234) and resolves 'நேற்று' (yesterday) relative to 13-12-2026 -> 12-12-2026.",
    initialValues: {
      complainant_name: "செல்வம்",
      complainant_address: "14-A, பாரதி தெரு, மதுரை",
      police_station_name: "மதுரை நகர காவல் நிலையம்",
      incident_date: "12-12-2026",
      item_identifiers: "TN-58-AB-1234",
      incident_description:
        "நேற்று எனது இல்லத்தின் முன்பு நிறுத்தி வைக்கப்பட்டிருந்த எனது இருசக்கர வாகனம் (பதிவு எண்: TN-58-AB-1234) காணாமல் போய்விட்டது.",
    },
    checkFlags: {
      incident_date: {
        reason: "Relative date resolved ('நேற்று' -> 12-12-2026)",
        source: "நேற்று நடந்த திருட்டு பற்றி புகார் கொடுக்கிறேன்.",
      },
      item_identifiers: {
        reason: "Compound identifier protected by grounding.py",
        source: "வண்டி நம்பர் TN-58-AB-1234.",
      },
    },
    questions: [
      {
        id: "phone",
        prompt: "இன்னும் சொல்ல வேண்டியது: உங்கள் கைபேசி எண்",
        promptEn: "Still to mention: your phone number",
        quickReplyLabel: "Speak: '98765 43210'",
        quickReplyText: "98765 43210",
        apply: () => ({ complainant_phone: "9876543210" }),
        newChecks: {},
      },
    ],
    renderHtml: (v, mark) => `
      <h3>காவல் நிலையப் புகார் மனு</h3>
      <p><strong>அனுப்புநர்:</strong> ${mark(v, "complainant_name", "[பெயர்]")}, ${mark(v, "complainant_address", "[முகவரி]")}<br>
      <strong>கைபேசி:</strong> ${mark(v, "complainant_phone", "[கைபேசி எண்]")}<br>
      <strong>பெறுநர்:</strong> ஆய்வாளர் அவர்கள், ${mark(v, "police_station_name", "[காவல் நிலையம்]")}</p>
      <p><strong>சம்பவத் தேதி:</strong> ${mark(v, "incident_date", "[தேதி]")} &nbsp;|&nbsp; <strong>அடையாள எண்:</strong> ${mark(v, "item_identifiers", "[எண்]")}</p>
      <p>ஐயா, ${mark(v, "incident_description", "[நடந்த விவரம்]")} உடனடியாக நடவடிக்கை எடுத்து வாகனத்தைக் கண்டுபிடித்துத் தருமாறு கேட்டுக்கொள்கிறேன்.</p>
    `,
  },

  rental_hi: {
    label: "Hindi — House Rental Agreement",
    language: "hi",
    docTitle: "मकान किराया समझौता",
    transcript:
      "मेरा नाम राजेश शर्मा है। मैं जयपुर के मकान नंबर 18, नेहरू नगर को अमित वर्मा को 12000 रुपये मासिक किराये और 36000 रुपये अग्रिम राशि पर 11 महीने के लिए किराये पर दे रहा हूँ।",
    translation:
      "Meaning: My name is Rajesh Sharma. I am renting House No. 18, Nehru Nagar, Jaipur to Amit Verma for ₹12,000/month and ₹36,000 advance for 11 months.",
    initialValues: {
      owner_name: "राजेश शर्मा",
      tenant_name: "अमित वर्मा",
      property_address: "मकान नंबर 18, नेहरू नगर, जयपुर",
      monthly_rent: "12000",
      advance_amount: "36000",
      term_months: "11",
    },
    checkFlags: {
      property_address: {
        reason: "Normalized place marker ('जयपुर के' -> 'जयपुर')",
        source: "मैं जयपुर के मकान नंबर 18, नेहरू नगर को...",
      },
    },
    questions: [
      {
        id: "start",
        prompt: "अभी बताना बाकी है: समझौता शुरू होने की तारीख",
        promptEn: "Still to mention: start date of the agreement",
        quickReplyLabel: "Speak: '1 जनवरी 2027 से'",
        quickReplyText: "1 जनवरी 2027 से",
        apply: () => ({ start_date: "01-01-2027", end_date: "30-11-2027" }),
        newChecks: {
          end_date: {
            reason: "Auto-computed: 01-01-2027 + 11 months - 1 day",
            source: "Computed deterministically",
          },
        },
      },
    ],
    renderHtml: (v, mark) => `
      <h3>मकान किराया समझौता</h3>
      <p>यह किराया समझौता मकान मालिक <strong>${mark(v, "owner_name", "[मकान मालिक]")}</strong> और किरायेदार <strong>${mark(v, "tenant_name", "[किरायेदार]")}</strong> के बीच किया जाता है।</p>
      <p><strong>संपत्ति:</strong> ${mark(v, "property_address", "[पता]")}</p>
      <p><strong>मासिक किराया:</strong> रु. ${mark(v, "monthly_rent", "[किराया]")}/- (बारह हजार रुपये मात्र) | <strong>अग्रिम राशि:</strong> रु. ${mark(v, "advance_amount", "[अग्रिम]")}/-</p>
      <p><strong>अवधि:</strong> ${mark(v, "start_date", "[प्रारंभ तिथि]")} से ${mark(v, "end_date", "[समाप्ति तिथि]")} तक (${mark(v, "term_months", "[माह]")} माह)।</p>
    `,
  },
};

const scenarioEl = document.getElementById("demo-scenario");
const transcriptEl = document.getElementById("demo-transcript");
const translationEl = document.getElementById("demo-translation");
const extractBtn = document.getElementById("demo-extract-btn");
const resetBtn = document.getElementById("demo-reset-btn");
const followupPanel = document.getElementById("demo-followup");
const followupQ = document.getElementById("demo-fq-text");
const followupQEn = document.getElementById("demo-fq-en");
const followupInput = document.getElementById("demo-fq-input");
const followupSubmit = document.getElementById("demo-fq-submit");
const followupSkip = document.getElementById("demo-fq-skip");
const followupQuick = document.getElementById("demo-fq-quick");
const previewEl = document.getElementById("printable-doc");
const groundingEl = document.getElementById("demo-grounding");
const printBtn = document.getElementById("demo-print-btn");
const apiInput = document.getElementById("demo-api-url");
const apiStatus = document.getElementById("demo-api-status");

let state = {
  key: "rental_ta",
  extracted: false,
  values: {},
  checks: {},
  qIndex: 0,
};

function renderMark(values, fieldKey, placeholder) {
  const val = values[fieldKey];
  if (!val) {
    return `<span class="doc-blank">${placeholder}</span>`;
  }
  const flag = state.checks[fieldKey];
  if (flag) {
    return `<span class="doc-check" title="${flag.reason}">${val}</span>`;
  }
  return `<span class="doc-filled">${val}</span>`;
}

function renderDocument() {
  const sc = SCENARIOS[state.key];
  const vals = state.extracted ? state.values : {};
  previewEl.innerHTML = sc.renderHtml(vals, renderMark);

  const flagEntries = Object.entries(state.checks);
  if (!state.extracted || flagEntries.length === 0) {
    groundingEl.innerHTML = "";
  } else {
    groundingEl.innerHTML = flagEntries
      .map(
        ([k, info]) =>
          `<div class="grounding-item"><strong>Check this (${k}):</strong> ${info.reason} <br><em>Source:</em> "${info.source}"</div>`
      )
      .join("");
  }
}

function renderFollowup() {
  const sc = SCENARIOS[state.key];
  if (!state.extracted || state.qIndex >= sc.questions.length) {
    followupPanel.hidden = true;
    return;
  }
  const q = sc.questions[state.qIndex];
  followupPanel.hidden = false;
  followupQ.textContent = q.prompt;
  followupQEn.textContent = q.promptEn;
  followupInput.value = "";
  followupQuick.innerHTML = "";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "chip-btn";
  btn.textContent = q.quickReplyLabel;
  btn.addEventListener("click", () => {
    followupInput.value = q.quickReplyText;
    answerCurrentQuestion();
  });
  followupQuick.appendChild(btn);
}

function loadScenario(key) {
  const sc = SCENARIOS[key];
  state = {
    key,
    extracted: false,
    values: {},
    checks: {},
    qIndex: 0,
  };
  transcriptEl.value = sc.transcript;
  translationEl.textContent = sc.translation;
  followupPanel.hidden = true;
  renderDocument();
}

function answerCurrentQuestion() {
  const sc = SCENARIOS[state.key];
  const q = sc.questions[state.qIndex];
  if (!q) return;
  const typed = followupInput.value.trim();
  if (typed) {
    Object.assign(state.values, q.apply(typed));
    Object.assign(state.checks, q.newChecks || {});
  }
  state.qIndex += 1;
  renderDocument();
  renderFollowup();
}

for (const [k, sc] of Object.entries(SCENARIOS)) {
  const opt = document.createElement("option");
  opt.value = k;
  opt.textContent = sc.label;
  scenarioEl.appendChild(opt);
}

scenarioEl.addEventListener("change", () => loadScenario(scenarioEl.value));

extractBtn.addEventListener("click", () => {
  const sc = SCENARIOS[state.key];
  state.extracted = true;
  state.values = { ...sc.initialValues };
  state.checks = { ...sc.checkFlags };
  state.qIndex = 0;
  renderDocument();
  renderFollowup();
});

resetBtn.addEventListener("click", () => loadScenario(state.key));

followupSubmit.addEventListener("click", answerCurrentQuestion);
followupSkip.addEventListener("click", () => {
  state.qIndex += 1;
  renderFollowup();
});

printBtn.addEventListener("click", () => window.print());

// Optional live backend health ping if user provides a running server URL
const urlParamApi = new URLSearchParams(window.location.search).get("api");
if (urlParamApi) {
  apiInput.value = urlParamApi;
}
async function checkBackend() {
  const base = apiInput.value.trim().replace(/\/$/, "");
  if (!base) {
    apiStatus.textContent = "Demo Mode (Offline Simulator)";
    return;
  }
  try {
    const res = await fetch(`${base}/api/status`);
    const data = await res.json();
    apiStatus.textContent = data.sarvam_key_set
      ? "Live Backend Connected (Sarvam Ready)"
      : "Live Backend Connected (No API Key)";
  } catch {
    apiStatus.textContent = "Server Unreachable (Using Demo Mode)";
  }
}
apiInput.addEventListener("change", checkBackend);

loadScenario("rental_ta");
checkBackend();
