# Sol Aavanam: product plan and hackathon guide

Written 12 December 2026, from a review of the code and docs plus web research. The app was not run for this review.

**Contents:** [Hackathon plan](#1-hackathon-plan) · [Follow-up questions build guide](#2-build-guide-follow-up-questions) · [Template build guide](#3-build-guide-templates-from-a-pasted-document) · [Product review](#4-product-review) · [Template feature](#5-template-feature-product-view) · [Priorities](#6-priorities) · [Market and revenue](#7-market-and-revenue) · [Path to market](#8-path-to-market) · [Metrics](#9-measuring-adoption-and-revenue) · [Risks](#10-risks-and-open-questions)

---

## 1. Hackathon plan

**Demo in one line:** speak, leave something out, and the app asks for it before making the document.

**Headline feature: follow-up questions.** It is smaller and safer than templates, works with the five existing formats, and is easy to show. Templates (section 3) don't fit in today's 5 hours.

Check the hackathon rules on reusing existing code. If only new work counts, say clearly that the base app existed already.

### Before you start (30 minutes)

- [ ] Opt out of model training in the Sarvam account.
- [ ] Check the Sarvam credit balance.
- [ ] `docker compose up --build`, then run one full rental agreement to confirm the base works.
- [ ] Create a branch.
- [ ] Write a made-up Tamil rental dictation that leaves out the start date and one witness. Use no real names or numbers.

### Build order (5 hours of build time, one developer)

Do the checklist above tonight, so it doesn't use build time.

| Clock | Task | Done when |
|---|---|---|
| 0:00–0:45 | Extract endpoint accepts a list of fields to look for | A test call fills only those fields |
| 0:45–1:00 | Copy the rental questions from section 2 into the code | Each required field is covered |
| 1:00–2:45 | Chat panel: one question at a time, type or speak, skip | An answer shows its understood value |
| 2:45–3:30 | Merge answers into the document; calculate the end date | The preview shows the answers |
| 3:30–4:30 | Fix bugs, rehearse, record the backup video | Demo runs twice without a fix |
| 4:30–5:00 | Buffer | |

**Core scope:** follow-up questions for the rental agreement, in Tamil, run locally. Nothing else is dropped; it is all listed below for when the core is done.

**Check at 2:45.** If the chat panel doesn't work yet, postpone these (in order) until it does:

1. Voice answers: accept typing first (voice is better for the demo, so come back to it first).
2. Keeping the panel on step 1: show it above the hidden document on step 2 for now.
3. All questions except the start date and witnesses, the two things the demo leaves out.

**Stop adding features to the demo path at 3:30.** Work on anything below only after the rehearsal passes, on a separate branch, so it can't break the demo.

### If time permits

Work top to bottom. Times are estimates.

**A. Finish the headline feature**

- [ ] Police complaint questions (0.5 h)
- [ ] Questions for address change and petition (0.5 h)
- [ ] Questions for the sale agreement, grouped, since it has 27 required fields (0.5 h)
- [ ] All the tests in section 2 (0.5 h)
- [ ] Keep open questions across a page reload (0.25 h)

**B. Safety (required before any public link)**

- [ ] Rate limit on `/api/*` (0.5 h)
- [ ] Access code and spending cap (0.5 h)
- [ ] Consent notice saying what is sent to Sarvam, and a "clear my data" button (0.5 h)
- [ ] Check that no personal data reaches the logs (0.25 h)

**C. Quick product improvements**

- [ ] Turn grammar correction off by default (0.25 h)
- [ ] Mic on number, amount and date boxes (0.5 h)
- [ ] Amounts in words (1 h)
- [ ] Show the source sentence beside each extracted value (1 h)
- [ ] "Check this" for dates and long text (1 h)
- [ ] Progress message and polling backoff for long recordings (1 h)

**D. Templates from a pasted document** (section 3, about 5.5 h in full)

- [ ] Draft endpoint and substitution (2 h)
- [ ] Review and save screen (2 h)
- [ ] Extract and preview with a custom template (1.5 h)
- [ ] "What to mention" and follow-up questions from the template's fields
- [ ] Substitution and validation tests

**E. Larger features (unlikely in the hackathon)**

- [ ] Word export
- [ ] Read the document aloud
- [ ] Phone support or WhatsApp voice notes
- [ ] Operator dashboard: customer records, reprint, letterhead
- [ ] Usage events for the metrics in section 9
- [ ] More formats (RTI, legal notice, affidavit)
- [ ] Photo of an ID to fill names and addresses (after privacy handling)
- [ ] Login and database
- [ ] Shared template library, lawyer-reviewed badge, report button
- [ ] Ratings and recommendations
- [ ] Paid public templates with a share for the typist (four stages in section 5)
- [ ] Payments and document packs

**F. Not code (after the hackathon)**

- [ ] Visit 10 to 15 typing centres; collect five shops' formats
- [ ] Lawyer and native-reader review of the templates
- [ ] Accuracy test set of 50 to 100 recordings
- [ ] Terms of use and data protection review
- [ ] Choose public branding without "Wispr"

### Demo script (3 minutes)

1. The problem: one person dictates, another types.
2. Choose rental agreement and speak in Tamil, leaving out the start date.
3. Confirm. The app asks "When does the agreement start?"
4. Answer by voice. Show the understood value and the calculated end date.
5. Show the filled document and print.
6. Next: shops' own templates. Who pays: typing centres, per document pack.

Record a backup video in case the network or the speech service fails.

---

## 2. Build guide: follow-up questions

**Update 13 December: LangGraph runs this flow.** It replaces parts of "Changes by file" below.

- Done: field filtering, question rules (`app/follow_up.py`), the graph (`app/flow.py`), and the endpoints `POST /api/documents/{id}/session` and `POST /api/sessions/{id}/answer` (`app/sessions_api.py`).
- Left: question wording (`ask_<id>` in `i18n`), the chat panel calling those two endpoints, merging into the document, and the end date. `followup.js` needs no question rules.

### Flow

1. Speak, check the text, confirm (as today).
2. The app extracts the details and stays on step 1.
3. If required details are missing, a chat asks for them.
4. The user speaks, types or skips.
5. Step 2 opens with the document filled. Its boxes stay for corrections.

Questions come after extraction, because until then the app does not know what is missing.

### Rules

- Write the questions yourself, one per field or group. No model is needed to invent them.
- Group related details.
- Ask about money, dates and names first, at most about 5 questions. The rest stay as boxes on step 2.
- Always offer "Skip, I'll fill it later".
- Show the understood value: "Start date: 01-01-2027. Correct?"
- Extract from an answer only for the fields asked.
- Don't ask what code can calculate.
- **Don't append answers to the transcript.** Re-extracting everything costs more and can change correct values, and `documents.js` treats changed text as a new document.

### Rental questions, in order

| Fields | Question |
|---|---|
| `monthly_rent`, `advance_amount` | What are the monthly rent and the advance? |
| `start_date`, `term_months` | When does the agreement start, and for how many months? |
| `owner_name`, `tenant_name` | Who is the owner and who is the tenant? |
| `witness1_name`, `witness2_name` | Who are the two witnesses? |
| `rent_due_day` | By which day of the month is rent due? |
| `notice_period_months` | How many months' notice must be given? |
| `owner_address` | What is the owner's address? |
| `tenant_address`, `tenant_contact` | What are the tenant's address and phone number? |
| `property_address`, `property_description` | Where is the house, and what does it include? |
| `agreement_date` | What date should the agreement carry? |
| `end_date` | When does it end? (only if it can't be calculated) |

Skip a question when all its fields are filled. If only some are missing, ask for those only, so keep a single-field wording too.

### Changes by file

| File | Change |
|---|---|
| `app/documents_api.py` | `ExtractRequest` gets an optional `only: list[str]`; reject unknown keys |
| `app/extraction.py` | With `only`, list just those fields and tell the model the speaker is answering a question about them |
| `app/static/followup.js` (new) | Question list, chat panel, skip, confirm |
| `app/static/documents.js` | After extraction, hold the document while questions are open; merge answers into `values` and `check` |
| `app/static/dictation.js` | Stay on step 1 while questions are open (`showStep` uses only `draft.confirmed` today) |
| `app/static/index.html`, `i18n/en.json`, `i18n/ta.json` | Panel and question strings |

Notes:

- Reuse `FieldDictation.attach` on the answer box; it already records and transcribes.
- Build the question on the server side from field keys. Don't send question text from the browser into the model prompt.
- Run the "Check this" rules against the answer text only.
- A typed answer to a single-field question can go straight into the field without a model call.
- Save open questions in `state.doc`, so a page reload does not lose them.

### End date

When `start_date` is `DD-MM-YYYY` and `term_months` is a number, the end date is the start date plus those months, minus one day. Have the reviewer confirm that convention. Otherwise ask.

### Tests worth writing

- `only` limits the fields in the prompt and rejects unknown keys.
- End date across a year end, a month end and a leap year.
- No question for a filled or computed field; skip leaves the box blank.
- Merging an answer leaves other values unchanged.

---

## 3. Build guide: templates from a pasted document

### Key idea

**The model should not rewrite the document.** Ask it only which pieces of text are blanks. Your code then replaces those pieces in the original. This keeps the shop's wording exact (the same rule your app already follows) and keeps the model's reply short, well inside the 4096 output token limit.

Model reply:

```json
{
  "name": "House rental agreement (Murugan typing centre)",
  "blanks": [
    {"original": "முருகன்", "key": "owner_name", "label": "Owner name", "type": "name"},
    {"original": "8000", "key": "monthly_rent", "label": "Monthly rent", "type": "amount"}
  ]
}
```

Template your code builds, in the shape the app already renders:

```json
{
  "id": "custom_ab12",
  "language": "ta",
  "name": "House rental agreement (Murugan typing centre)",
  "legal": true,
  "optionalClauses": {},
  "fields": [
    {"key": "owner_name", "label": "Owner name", "localLabel": "Owner name",
     "type": "name", "required": true, "hint": "Owner name"}
  ],
  "blocks": [
    {"type": "title", "text": "custom_ab12.title"},
    {"type": "p", "text": "p1"}
  ],
  "text": {
    "custom_ab12.title": "வீட்டு வாடகை ஒப்பந்தப் பத்திரம்",
    "p1": "என் பெயர் {owner_name} ...",
    "common.subject": "பொருள்"
  }
}
```

`DocRender` already fills `{key}` placeholders in `p` blocks, so rendering should need no change.

### Storage

Keep templates in the browser's `localStorage`. They stay private, and you need no database, login or writable volume (the container runs as a non-root user with no data folder). The limit: templates don't move between computers. The browser sends the template along with each extract request.

### Changes by file

| File | Change |
|---|---|
| `app/templates_api.py` (new) | Draft endpoint: call `chat(..., json_output=True)`, validate, substitute |
| `app/main.py` | Include the new router |
| `app/documents_api.py` | Accept the template in the extract request for `custom_` ids, then reuse `extract_values` |
| `app/static/documents.js` | List saved templates for the current language; load them locally in `loadTemplate`; send the template in `create()`; refresh the list after saving (`listLanguage = null`) |
| `app/static/guide.js` | For custom ids, list the field labels. Today `GUIDES` is hardcoded |
| `app/static/index.html` | Paste box and review screen |
| `app/static/i18n/*.json` | New screen strings |
| `app/static/styles.css` | Optional icon class for custom templates |

### Substitution rules

- Remove any `{` or `}` from the pasted text first.
- Ignore a blank whose `original` is not found in the text.
- Replace the longest originals first, so a short value does not break a longer one.
- Two fields with the same value (two equal dates) need the user to check.
- Tamil endings can stay attached to a placeholder. Let the user edit the paragraph.

### Safety checks on the server

- Pasted text: cap it (for example 8,000 characters).
- At most 40 fields. Keys match `^[a-z0-9_]{1,40}$`.
- Type is one of `name`, `number`, `amount`, `date`, `text`, `long`.
- Labels and hints at most 100 characters, name at most 80. These go into the model's system prompt, so treat them as untrusted.
- Tell the model the pasted text is data and to ignore instructions inside it.
- Build page content with `textContent`, never `innerHTML`.
- The model can miss a real name or number. The review screen must show the whole template before saving.
- Do not log or store the pasted original.

### Tests worth writing

- Substitution: longest first, missing original, repeated value, braces in input.
- Validation: bad key, unknown type, too many fields.
- Rendering a custom template with `DocRender` (it already exports for Node).

---

## 4. Product review

**Verdict:** a good proof of concept, not yet a sellable product. The biggest unknown is whether people will pay; the repo records no user interviews or accuracy data.

**Main recommendation:** don't start by replacing the typist. Sell to the typist. Typing centres, document writers and e-Sevai operators have the customers, can check the output, and use desktops.

### Good

- Clear problem: two people become one.
- Safe design: fixed wording comes from templates; the model only supplies details. Strict sale terms are off by default.
- Real engineering on Indian-language problems: pause shortening, restoring numbers like `112/3`, "Check this" flags, reviewed grammar diff.
- Simple and cheap to run: FastAPI, plain JavaScript, no database.
- Honest limitations in the README.

### Bad

| Severity | Issue | Why it matters |
|---|---|---|
| Critical | No login or rate limit on `/api/*` | Anyone can spend your Sarvam credits once it is public |
| Critical | Sarvam's policy uses content for training unless you opt out | Names, addresses and complaints are included |
| Critical | Accuracy unmeasured; owner and tenant were swapped in a test | "Check this" would not catch a swap |
| High | Templates come from blogs, with no lawyer or native-reader review | Wrong clauses or wording destroy trust |
| High | Desktop only | Most individuals would arrive on a phone |
| High | Dates and long text are never flagged | A complaint's incident description gets no check |
| Medium | 17 required fields for rental, 27 for sale | Many blanks to fill |
| Medium | No mic on number, amount or date boxes | Hard for people who don't type comfortably |
| Medium | No automated tests, analytics or saved history | Risky to change, nothing learned from use |

### Bottlenecks

1. **Long recordings.** `sarvam_batch.py` polls every 4 seconds (15 requests a minute per job). The pay-as-you-go batch limit is 20 a minute, so two recordings over 29 seconds at the same time can exceed it. Poll with backoff, share one queue, move to a higher plan (100 a minute), or test the streaming API.
2. **Waiting.** A request can hang for up to 5 minutes with no progress shown.
3. **One supplier** for speech and language. The sarvam-105b price is marked introductory until the end of 2026.
4. **Human review** of 5 formats in 4 languages (20 combinations). Launching in Tamil only cuts this to 5.

### Improvements before launch

- Rate limits, access codes and a spending cap.
- Consent notice, a "clear my data" button for shared computers, no personal data in logs.
- Calculate the end date and amounts in words in code.
- Show the source sentence beside each extracted value.
- Turn grammar correction off by default (extra cost and delay, and it missed errors).
- A test set of 50 to 100 recordings across accents and noise, scored per field.

### New features, after first paying users

1. Operator dashboard: customer records, reprint, shop letterhead.
2. Word export.
3. Spoken follow-up questions for missing fields (probably the strongest differentiator).
4. Read the document aloud.
5. Phone recording or WhatsApp voice notes.
6. More formats, chosen from what operators ask for (RTI, legal notice, affidavit).
7. Photo of an ID to fill names and addresses, once privacy handling is solid.

---

## 5. Template feature: product view

**Build private templates for shops first; sharing and ratings later.**

Why: shops already have formats; you get local variety without writing each one; a shop with many saved templates is less likely to leave.

| Risk | Response |
|---|---|
| A popular template can be legally wrong | Keep ratings separate from a "Lawyer reviewed" badge |
| Old documents contain personal data | Turn it into blanks, user confirms, keep no original |
| Shops may not want to share formats | Private by default, sharing opt-in |
| Unfair clauses, spam, copied content | Review before publishing, report button |
| Too few users for ratings | Delay ratings |

| Stage | What | Start when |
|---|---|---|
| 1 | Add pilot shops' formats by hand | During the pilot |
| 2 | Self-serve private templates | Shops keep asking for new formats |
| 3 | Shared library of reviewed templates | Shops are willing to share |
| 4 | Ratings and recommendations | Enough use to compare |

For recommendations, prefer use signals over stars: how often printed, how much edited, whether used again. Rank by language and district if formats differ.

A template starts in one language; translations need review. A public version needs a database, logins and version history. Revenue: a few private templates in the paid pack, charge for more; an author revenue share could come much later.

**Test before building the full version:** ask five shops for their rental agreement and police complaint formats, with personal details removed. Very different and willing to share: strong support. Nearly identical: a few reviewed templates are enough.

### Paid public templates (typist revenue share)

A typist marks a template private or public. Users pay to use public ones and the author gets a share. A possible growth engine, but it needs both enough good templates and enough paying users, so build it last.

**For:** a reason to share formats; local formats without writing them; authors are paid only when something sells.

| Problem | Possible answer |
|---|---|
| Easy to copy once printed or re-uploaded | Sell the convenience of voice filling; block obvious duplicates |
| Typists may lose their own customers | Ask them before building |
| Many shops use nearly the same format, so ownership is unclear | Don't promise exclusivity |
| Small earnings for most templates | Don't advertise income |
| Built-in templates are free | Public ones must offer something clearly extra |
| Charging for a stranger's legal wording | Review before publishing |
| Payouts need identity checks, tax, refunds and fraud control | Start with credits; see an accountant before paying cash |

**Illustration:** on a ₹49 document, after 18% GST (assuming it is included), about ₹4 running cost and ₹1 payment fees, roughly ₹36 is left. At a 30% share the typist gets about ₹110 for 10 uses a month, ₹1,100 for 100, ₹11,000 for 1,000. Usage per template is unknown.

| Stage | What |
|---|---|
| 1 | Private templates only |
| 2 | Private or public choice; public ones free and reviewed, to see whether anyone shares or uses them |
| 3 | Credits for authors: free documents for their shop when others use their template |
| 4 | Cash revenue share, once some templates have steady use |

**Test:** on shop visits, ask "Would you share this format if you earned ₹10 each time someone used it?" Then ask them to hand one over.

**Hackathon:** don't build it. Mention it on the "next" slide as an untested business model.

---

## 6. Priorities

| Rank | Work | Why here |
|---|---|---|
| 1 | Rate limits, training opt-out, consent | Unsafe to launch without them |
| 2 | Accuracy test set and reviewed Tamil templates | More templates would spread errors |
| 3 | Shop pilot, their formats added by hand | Shows demand and how formats differ |
| 4 | Follow-up questions for missing details | Helps every user with the existing formats |
| 5 | Self-serve private templates | Keeps shops, supports a paid plan |
| 6 | Dashboard, Word export | Order from pilot feedback |
| 7 | Shared library, ratings, recommendations | Needs many users and review |

Move templates up if most shops won't use the product without their own format. Move them down if formats are nearly the same. Putting follow-up questions and templates ahead of the dashboard and export is a judgement, not a tested fact.

---

## 7. Market and revenue

| Alternative | What it does | Your opening |
|---|---|---|
| Typist or document writer | Knows local formats | Speed and volume; make them your customer |
| PleadEasy | Voice to court drafts for advocates, includes Tamil, ₹499 a month | Avoid court drafting; serve everyday documents |
| TNREGINET online drafting | Government drafting of sale, lease and other deeds | Don't compete on registrable deeds |
| Online rental services | From ₹1,899 + GST at IndiaFilings | Cheaper draft-only option, without stamping |
| Phone voice typing | Free text, no format | Format and field filling are your value |

Lead with Tamil and three documents: police complaint, petition, rental agreement. Hold the sale agreement (highest legal risk, one blog sample).

| Model | Starting price to test | When |
|---|---|---|
| Operator packs | ₹499 for 25 documents | First |
| Pay per document | ₹49, free preview, pay to print | Second |
| Operator subscription | ₹999 a month with a fair-use cap | After repeat use |
| White-label or API (banks, NGOs, legal aid) | Contract | Later |
| Lawyer review add-on | Revenue share, after checking professional rules | Later |

**Cost per document: roughly ₹3 to ₹5** (estimate: about 7 minutes of audio at ₹0.49 a minute plus under ₹0.50 of model use, before GST). Payment fees, hosting and support are extra.

**Illustration only:** 10 documents a day for 25 days at ₹20 each is ₹5,000 a month from one shop. Twenty such shops is ₹1 lakh a month.

---

## 8. Path to market

Assumes one or two developers.

| When | Do | Move on if |
|---|---|---|
| Weeks 1–2 | Visit 10 to 15 typing centres: what they type, how often, what they charge, would they pay | 5 agree to pilot |
| Weeks 2–5 | Critical fixes, lawyer and native-reader review of Tamil templates, accuracy test set | Names and numbers at least 95% correct, errors visible in review |
| Weeks 6–9 | Free pilot in 5 shops, sitting with them | 3 use it weekly without prompting |
| Weeks 10–12 | Charge | 3 pay, then buy again |

If shops won't pay, try advocates' clerks or NGOs before building more.

---

## 9. Measuring adoption and revenue

**Main metric: documents printed per week.**

| Stage | Measure | How to improve |
|---|---|---|
| Funnel | Record → confirm → create → print | Fix the biggest drop first |
| Quality | Share of extracted fields users edit | Prompts, vocabulary, test cases |
| Speed | Minutes from first recording to print, against the typist | Follow-up questions, fewer required fields |
| Adoption | Shops active weekly and at week 4 | Onboarding, their own formats |
| Revenue | Revenue per shop, repeat purchases, margin per document | Packs, more document types |

Log events and field names only, never transcripts or values. "Print pressed" does not prove a document was used, so ask operators each week.

---

## 10. Risks and open questions

- **Data protection:** main DPDP obligations are generally dated 13 May 2027. Build consent and deletion now.
- **Liability:** "Draft only" helps but won't cover everything. Get terms of use written before charging.
- **Name:** keep "Wispr" out of public branding; Wispr Flow is an existing voice-typing product.
- **Advantage:** not the AI, which others can buy. It is reviewed local formats, operator relationships and knowing where extraction fails.

Still unknown:

- [ ] Will typing centres pay, and how much per document?
- [ ] What do typists and document writers charge today?
- [ ] How much do formats differ between shops?
- [ ] How accurate is extraction across speakers and noise?
- [ ] Tamil Nadu rules on tenancy registration and stamp duty for your documents.

## Sources

Checked 12 December 2026. Confirm prices and limits again before relying on them.

- [Sarvam pricing and rate limits](https://docs.sarvam.ai/api-reference-docs/pricing)
- [Sarvam privacy policy](https://www.sarvam.ai/privacy-policy)
- [PleadEasy](https://www.pleadeasy.in/)
- [Tamil Nadu online drafting facility](https://www.livehomes.in/newsletter-details/Tamil-Nadu-Introduces-Four-Step-Online-Facility-for-Drafting-Property-Registration-Documents) (secondary source)
- [IndiaFilings rental agreement pricing](https://www.indiafilings.com/rental-agreement/pricing)
- [DPDP Act and Rules timeline](https://www.taxmann.com/post/blog/analysis-indias-dpdp-act-and-rules/)
- Document format sources: [templates-research.md](templates-research.md)
