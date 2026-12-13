# Sol Aavanam

## Always use TDD

Every feature and bug fix in this project is built test first:

1. **Red:** write one failing test for the next behaviour. Run it and check it fails for the expected reason.
2. **Green:** write the smallest code that makes it pass. Run the tests.
3. **Refactor:** clean up with the tests still passing.

Don't write production code before a failing test asks for it.

### In this project

- Python tests go in `tests/`, using pytest.
- JavaScript tests use Node's built-in runner (`node --test`). Put logic in pure functions that can be imported, as `app/static/docrender.js` does.
- Page wiring (DOM and microphone code) stays thin, so the logic behind it can be tested first. Check the wiring by hand in the browser.
- Tests never call Sarvam: replace the call with a fake. They must run without an API key and use no credits.

### Running tests

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # once
.venv/bin/pytest
```

`tests/conftest.py` has the fake model (`model`) and an `extract` helper for the endpoint.
There are no JavaScript tests yet; add the first one next to the Python tests.

## Orchestration: LangGraph

The document flow is a LangGraph graph in `app/flow.py`. Add new steps of that flow as nodes there, not as logic chained inside endpoints.

- A node that calls `interrupt()` runs again on resume, so keep model calls out of it.
- Don't let a model error escape a node after a resume: LangGraph keeps the old answer and ignores the retry. Store the failure in the state and ask again.
- Open sessions are in server memory only and are deleted when finished.
- Speech to text and grammar review are still separate endpoints.
