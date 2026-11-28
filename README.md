# Sol Aavanam (சொல் ஆவணம்)

**Speak in your own language. Get a typed document, ready to print.**

A voice-first proof of concept for writing rental agreements, complaints and
petitions in **Tamil, Telugu, Hindi or Kannada**, without knowing how to type in
that language.

- [The problem](#the-problem)
- [How it works](#how-it-works)
- [Run it](#run-it)
- [Try it](#try-it-with-a-key)
- [Under the hood](#under-the-hood)
- [Limitations](#limitations)

## The problem

Around register offices, getting a document typed in a regional language usually
takes two people: **one dictates, another types.** People pay a typist, wait, and
then get the document printed.

| | |
|---|---|
| **Who has it** | Anyone who needs a document in a regional language: tenants, landlords, petitioners, advocates, police staff and others |
| **What changes** | They dictate it themselves, check it, and take the PDF to a print shop |
| **How we would know it works** | Fewer visits to regional-language typists, and follow-up conversations with users about whether they still need one |
| **Main risks** | Each document has its own format; names and places must be exact; people speak informally, with slang or grammatical mistakes |

How the app responds to each risk:

| Risk | Response |
|---|---|
| People don't know the format | Five built-in formats, and a **What to mention** checklist shown while speaking |
| Names, places and numbers go wrong | Registrar-office vocabulary hints, **Check this** flags, an editable transcript and editable details |
| People don't speak in document order | They speak freely; the app picks out the details and places them in the format |
| Grammatical mistakes | Optional grammar correction that shows every change before it is used |

These reduce the risks. They do not remove them (see [Limitations](#limitations)).

## How it works

```mermaid
flowchart LR
    A[Choose a document] --> B[Speak freely]
    B --> C[Check and fix the text]
    C --> D{Grammar check on?}
    D -- yes --> E[Review changes] --> F[Fill the format]
    D -- no --> F
    F --> G[Fill gaps and edit] --> H[Print or save as PDF]
```

**Step 1, speak and check.** Pick a document. A checklist shows what to mention.
Record in your own words, in any order, as many times as you like, then correct
the text and confirm it.

**Step 2, document.** The document is created in the language you spoke, with a
live preview. Required details that were not said stay blank. Fill them in by
typing or by speaking into a box, then print.

### Documents

House rental agreement · Police complaint · Address change request ·
Property sale agreement · Petition to Collector or Tahsildar

All four languages share one format, based on Tamil samples. Headings and fixed
wording are written in each language.

### Features

- **Voice everywhere:** a main microphone, plus one beside each text box that
  needs regional-language text.
- **No invented wording:** fixed clauses come from template files. A language
  model supplies the details.
- **No silent terms:** strict sale terms (losing the advance, double refund) are
  off until the user turns them on.
- **Two screen languages:** switch the interface between English and the chosen
  regional language. This does not change what you speak or the document.
- **Print ready:** A4 output containing only the document, with a warning first
  if required details are blank or flagged.

## Run it

You need Docker with Docker Compose.

```bash
docker compose up --build
```

Open **<http://localhost:8000>**. No API key and no `.env` file are needed to start.

### Add a key for the voice and AI features

The app uses [Sarvam AI](https://www.sarvam.ai/), which is built for Indian
languages. Create a key in the Sarvam dashboard, then:

```bash
cp .env.example .env      # set SARVAM_API_KEY in .env
docker compose up -d      # restart with the key
```

Sarvam charges for usage. When checked on 28 November 2026, its documentation
listed speech-to-text at ₹0.49 per minute (excluding GST), with free credit at
signup. Language-model use is billed separately by tokens.

### Without a key

The app starts, shows **Key not set**, and never asks for a key to load.

| Works without a key | Needs a key |
|---|---|
| Main screen and both screen languages | Speech to text |
| Choosing a document and reading its checklist | Grammar correction |
| Typing and editing text | Creating a document, and therefore previewing and printing it |

## Try it (with a key)

1. Leave **Regional language** on Tamil and choose **House rental agreement**.
2. Press **Record**, allow the microphone, and read this (or use your own words):

   > என் பெயர் முருகன். கதவு எண் 22, காந்தி தெருவில் உள்ள என் வீட்டை குமார் என்பவருக்கு வாடகைக்கு விடுகிறேன். மாத வாடகை 8000 ரூபாய். முன்பணம் 30000 ரூபாய். ஒப்பந்தம் 11 மாதங்களுக்கு.

   *Meaning: My name is Murugan. I am renting my house at door number 22, Gandhi
   Street, to Kumar. The monthly rent is ₹8000, the advance is ₹30000, and the
   agreement is for 11 months.*
3. Press **Stop**, check the text, and confirm it. If grammar changes are
   suggested, choose which text to use.
4. On the document page, check who is the owner and who is the tenant. Expect a
   warning that the deposit is more than three months' rent. Details you did not
   say, such as the rent due day, should be blank.
5. Fill a blank, using the microphone beside a box if it has one.
6. Press **Print / Save as PDF**. In the print window, turn off "Headers and
   footers". The app first lists any blanks or flagged details.

Results come from AI models and can differ between runs.

**Browser:** this POC targets desktop browsers. Use a Chromium-based one such as
Chrome; others have not been tested. The microphone works on `localhost`; any
other address needs HTTPS.

## Under the hood

```mermaid
flowchart LR
    subgraph Browser
      UI[Plain HTML, CSS and JavaScript]
      MIC[Microphone capture to WAV]
    end
    API[FastAPI in Docker]
    subgraph Sarvam AI
      STT[Speech to text: saaras:v4]
      LLM[Language model: sarvam-105b]
    end
    MIC --> API
    UI <--> API
    API --> STT
    API --> LLM
    TPL[(Template files)] --> API
```

One FastAPI service, no front-end framework or build step, and no database or
login. Drafts are kept in the browser.

### Problems we had to solve

**Pauses broke sentences.** Sending a recording in parts, or with long silences,
made the transcript end sentences at pauses. The app now keeps each recording
whole and shortens silences to about 0.3 seconds before upload
(`app/static/audio.js`).

**Recordings longer than 30 seconds.** Sarvam's quick request is limited to 30
seconds. Audio up to 29 seconds (after shortening) uses it; longer audio uses a
Sarvam batch job (`app/sarvam_batch.py`).

**A survey number lost its second half.** In testing, `112/3` came back as `112`,
which means a different piece of land. When the transcript has one clear match,
the app restores the full number and flags it (`app/grounding.py`).

**Knowing what to double-check.** Names and numbers that are not in the transcript
word for word are marked **Check this**. So are addresses and places that differ
from the spoken words, for example after removing a spoken ending such as
"in" (`app/grounding.py`).

**Correction must not change facts silently.** Changes are shown word by word and
used only if the user accepts them. A section is left unchanged if its digits
change or its length changes a lot (`app/correction.py`).

**Keeping legal wording fixed.** `structure.json` defines each format and one file
per language holds its wording. The model returns field values only; for
free-text fields it writes text based on what was said. The app calculates the
sale balance itself.

### Project layout

```text
app/
  main.py              FastAPI app and health check
  transcribe_api.py    speech to text endpoint
  documents_api.py     document formats and detail extraction
  correction_api.py    grammar correction endpoint
  sarvam*.py           Sarvam clients: quick, batch and chat
  extraction.py        instructions and parsing for picking out details
  grounding.py         "Check this" rules and number restoring
  correction.py        grammar correction and its safety rules
  vocabulary.py        registrar-office recognition hints
  doc_templates/       shared format plus wording in ta, te, hi, kn
  static/              the web interface; static/i18n/ holds screen text
docs/templates-research.md   sources behind the document formats
```

### Configuration

| Variable | Required | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | No | Turns on speech to text, document creation and grammar correction |

### Add a screen and speaking language

A new language needs `app/static/i18n/<code>.json` (screen text), an entry with
its speech code in `app/static/i18n/languages.json`, and document wording in
`app/doc_templates/<code>.json`. For good results, also add hints in
`app/vocabulary.py` and the language's name in `app/extraction.py`. Check that
Sarvam supports it.

### Useful commands

| Task | Command |
|---|---|
| Rebuild after changing the code | `docker compose up --build -d` |
| Follow logs | `docker compose logs -f` |
| Stop | `docker compose down` |

## Limitations

- **Drafts only, not legal advice.** The formats come from unofficial online
  samples; no official template was obtained. No lawyer has reviewed them. Check
  stamp duty and registration rules for agreements.
- **Translations need review.** The screen text and document wording have not been
  reviewed by native readers. Using a Tamil-based format in other languages may
  not match what local offices expect.
- **AI can be wrong.** Words, names and numbers can be misheard, missed or
  repeated. Owner and tenant were swapped in one test. **Check this** does not
  catch every error, so read the whole document.
- **Grammar correction is limited.** It missed tense errors in Telugu and Kannada
  tests, and it can change meaning. It is on by default and can be switched off.
- **Accuracy is not measured.** There has been no systematic test across speakers,
  accents or noisy places.
- **Privacy.** Audio, and text used for correction or document creation, is sent to
  Sarvam. The app has no database; drafts stay in the browser's storage. Use
  made-up details for testing, especially on a shared computer.
- **Recording limits.** 10 minutes for the main recording and 2 minutes for a
  single box. Stopping mid-sentence and recording again can split the sentence.
- **Not included.** Login, saved document history, automatic language detection,
  amounts written in words, and an automated test suite in this repository.
- **Fonts** load from Google Fonts when online; otherwise system fonts are used.
