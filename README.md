# Sol Aavanam (சொல் ஆவணம்)

Voice-first document writing in Indian languages (proof of concept). You explain the details
by speaking, review the text, and the app arranges it into a document format.

## Run

```bash
docker compose up --build
```

Open <http://localhost:8000>. No API key or `.env` file is needed to start.

The app is a single FastAPI service. It has no database: drafts stay in the
browser, and nothing is stored on the server.

## Voice features key

```bash
cp .env.example .env      # then set SARVAM_API_KEY in .env
docker compose up -d      # restarts the app with the key
```

Without a key, the app shows "Key not set". The key is checked by Sarvam when
the first recording is sent.

## Display languages

The screen shows **one language at a time**. Use the switch at the top to choose
English or the regional language. The **Regional language** list (Tamil, Telugu,
Hindi, Kannada) also sets the language you speak and the language of your
document; viewing the screen in English does not change those. Both choices are
remembered by the browser.

To add a language, create `app/static/i18n/<code>.json` with the same keys as
`en.json`, and list it in `app/static/i18n/languages.json`.

After changing any file in `app/`, run `docker compose up --build -d`.

## The screen

Two steps. **1 Speak and check:** choose the document type at the top, record (or type), fix the text and confirm it;
the grammar checkbox is below the text box and any changes are reviewed here.
**2 Document.** Longer instructions are under **Help**. Empty optional boxes are
under **More details (optional)**. **System status** is at the top right.

**Look:** a voice-app style with a large microphone and a live sound wave. Fonts
load from Google Fonts when the browser is online; otherwise system fonts are used.

**What to mention:** once a document is chosen, a checklist under the microphone
shows what to say (`app/static/guide.js`). It is a reminder only: it does not
tick items off or check what you said.

## Dictation

1. Pick your language at the top right, press **Record**, allow the microphone and speak.
2. Press **Stop**, correct the text, then press **Confirm text**.

The text appears after you press Stop. A recording stops after 10 minutes.

**Pauses:** Sarvam tends to end a sentence at a long silence. So the browser keeps
the whole recording in one WAV file and shortens each silence to about 0.3 s
before sending it. Audio of up to 29 s after shortening uses Sarvam's quick
request; longer audio uses a Sarvam batch job. Pressing Stop in the middle of a
sentence and recording again can still split that sentence.

The text is kept in the browser. This app does not save audio; it is sent to
Sarvam for transcription.

Each request includes registrar-office words as recognition hints
(`app/vocabulary.py`). No separate grammar-correction step runs.

The microphone works on `localhost`; other addresses need HTTPS.

**Dictating into one box:** boxes that need regional text (names, addresses,
descriptions, the transcript) have a microphone button. In a short box the words replace
the text; in a large box they go in at the cursor. Selected text is replaced.
Date, number and amount boxes have no button. A box recording stops after 2 minutes.

## Grammar correction (optional)

On by default; the checkbox and its disclaimer are below the text box. While it
is ticked, the button reads **Check grammar and confirm**; it first sends the transcript to `sarvam-105b`,
shows the changes word by word, and you choose the corrected text or your own.
In testing it missed some mistakes, including wrong tenses in Telugu and Kannada.
A part is left unchanged if the correction altered a digit or changed its length
a lot. This guard does not protect names, or numbers written as words.
You can restore the earlier text until you edit it again.

## Documents

Before confirming, choose one of five formats: rental agreement, police
complaint, address change request, property sale agreement, or petition.
Confirming the text creates the document. To change the type, go back, pick
another and confirm again; the app asks first if you had edited the document.

- The document is written in the language you dictated in.
- `app/doc_templates/structure.json` is the format, based on Tamil samples
  (see `docs/templates-research.md`). `ta/te/hi/kn.json` hold the fixed wording.
- The `sarvam-105b` model only picks out field values; for free-text fields it
  writes sentences from what you said. It does not write the fixed wording.
- Missing required details stay blank. Names and numbers that are not in the
  transcript word for word are marked "Check this".
- Strict sale terms (forfeiting the advance, double refund) are off until turned on.
- The sale balance is calculated by the app.

**These are drafts, not legal advice.** No official template was obtained, and the
wording has not been reviewed by a lawyer or by native readers.

## Print / PDF

On the document page, press **Print / Save as PDF**. The browser's print window
opens; choose a printer or "Save as PDF" and turn off "Headers and footers".
Only the document prints, on A4. The app first warns about empty required boxes,
values still marked "Check this", or a document that no longer matches your text or type.
Empty required boxes print as lines.

## Useful commands

| Task | Command |
|---|---|
| Follow logs | `docker compose logs -f` |
| Stop | `docker compose down` |

## Current status

- [x] Setup: Docker Compose, FastAPI, main screen
- [x] Display languages: English plus Tamil, Telugu, Hindi or Kannada
- [x] Dictation: record, transcribe, edit and confirm
- [x] Document templates and formatting
- [x] Settings: grammar correction setting, on by default (language is chosen at the top right)
- [x] Print / PDF

Login is deliberately left out: this is a proof of concept.
