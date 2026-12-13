"""Sarvam batch speech-to-text, for recordings too long for one quick request.

The whole recording goes up as one file, so we never cut it into pieces.
Steps: create a job, upload the audio, start, poll, download the result.
"""
import asyncio
import logging
import time

import httpx

from app.config import settings
from app.sarvam_common import SpeechError, job_parameters, to_speech_error

log = logging.getLogger("uvicorn.error")

JOB_URL = "https://api.sarvam.ai/speech-to-text/job/v1"
AUDIO_NAME = "speech.wav"
POLL_SECONDS = 4  # initial poll interval; backs off to stay well under rate limits
MAX_POLL_SECONDS = 15
POLL_BACKOFF = 1.5
MAX_WAIT_SECONDS = 5 * 60
TIMEOUT = httpx.Timeout(60.0, connect=10.0)


async def _api(client: httpx.AsyncClient, method: str, path: str, body=None) -> dict:
    response = await client.request(
        method,
        f"{JOB_URL}{path}",
        headers={"api-subscription-key": settings.sarvam_api_key},
        json=body,
        timeout=TIMEOUT,
    )
    if not response.is_success:
        raise to_speech_error(response)
    return response.json()


async def _wait_for_result(client: httpx.AsyncClient, job_id: str) -> str:
    """Poll with backoff until the job ends. Returns the name of the output file."""
    deadline = time.monotonic() + MAX_WAIT_SECONDS
    delay = POLL_SECONDS
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        await asyncio.sleep(min(delay, remaining))
        delay = min(delay * POLL_BACKOFF, MAX_POLL_SECONDS)
        status = await _api(client, "GET", f"/{job_id}/status")
        state = status.get("job_state")
        if state not in ("Completed", "Failed", "PartiallyCompleted"):
            continue
        for task in status.get("job_details") or []:
            if task.get("state") == "Success" and task.get("outputs"):
                return task["outputs"][0]["file_name"]
        log.warning("Sarvam batch job ended without output (%s)", state)
        raise SpeechError("service_unavailable", 502)
    log.warning("Sarvam batch job did not finish in time")
    raise SpeechError("service_unavailable", 504)


async def _run_job(
    client: httpx.AsyncClient, audio: bytes, language: str, speech_code: str
) -> str:
    job = await _api(
        client, "POST", "",
        {"job_parameters": job_parameters(language, speech_code)},
    )
    job_id = job["job_id"]

    links = await _api(
        client, "POST", "/upload-files", {"job_id": job_id, "files": [AUDIO_NAME]}
    )
    # Storage links are pre-signed: the API key is deliberately not sent here.
    upload = await client.put(
        links["upload_urls"][AUDIO_NAME]["file_url"],
        content=audio,
        headers={"x-ms-blob-type": "BlockBlob", "Content-Type": "audio/wav"},
        timeout=TIMEOUT,
    )
    upload.raise_for_status()

    await _api(client, "POST", f"/{job_id}/start")
    output_name = await _wait_for_result(client, job_id)

    links = await _api(
        client, "POST", "/download-files", {"job_id": job_id, "files": [output_name]}
    )
    result = await client.get(
        links["download_urls"][output_name]["file_url"], timeout=TIMEOUT
    )
    result.raise_for_status()
    return str(result.json()["transcript"]).strip()


async def transcribe_long(
    client: httpx.AsyncClient, audio: bytes, language: str, speech_code: str
) -> str:
    try:
        return await _run_job(client, audio, language, speech_code)
    except httpx.HTTPError as error:
        # Do not log the error text: it can contain signed storage links.
        log.warning("Sarvam batch request failed: %s", error.__class__.__name__)
        raise SpeechError("service_unavailable", 502) from error
    except (ValueError, KeyError, TypeError, IndexError) as error:
        log.warning("Sarvam batch sent an unexpected response")
        raise SpeechError("service_unavailable", 502) from error
