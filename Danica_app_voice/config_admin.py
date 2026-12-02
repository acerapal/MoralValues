from pathlib import Path

from starlette.concurrency import run_in_threadpool
from starlette.endpoints import HTTPEndpoint
from starlette.requests import Request
from starlette.responses import Response, JSONResponse

from dotenv import load_dotenv

from .config_loader import get_config

load_dotenv(dotenv_path=Path(__file__).parent / ".env")


class TranscriptionEndpoint(HTTPEndpoint):
    """Receives an audio blob from the interview pages, sends it to OpenAI's
    transcription API, returns {"transcript": "..."}. No admin auth: participants
    are not logged in."""

    async def dispatch(self):
        request = Request(self.scope, receive=self.receive)
        if request.method != 'POST':
            response = Response('Method not allowed', status_code=405)
            await response(self.scope, self.receive, self.send)
            return

        try:
            form = await request.form()
            upload = form['audio']
            audio_bytes = await upload.read()
            filename = getattr(upload, 'filename', 'recording.webm') or 'recording.webm'
            language = form.get('language')
        except Exception as e:
            response = JSONResponse({'error': f'bad upload: {e}'}, status_code=400)
            await response(self.scope, self.receive, self.send)
            return

        if language not in {'en', 'es'}:
            response = JSONResponse(
                {'error': 'language must be "en" or "es"'},
                status_code=400,
            )
            await response(self.scope, self.receive, self.send)
            return

        response = await run_in_threadpool(
            self._transcribe, audio_bytes, filename, language
        )
        await response(self.scope, self.receive, self.send)

    def _transcribe(self, audio_bytes, filename, language):
        import io
        import os
        from openai import OpenAI

        cfg = get_config().get('llm', {})
        api_key_env = cfg.get("api_key_env", "OPENAI_API_KEY")
        api_key = os.getenv(api_key_env)
        if not api_key:
            return JSONResponse({'error': 'no API key configured'}, status_code=500)

        client = OpenAI(api_key=api_key)

        buf = io.BytesIO(audio_bytes)
        buf.name = filename  # the SDK infers the audio format from the extension

        transcription_prompt = {
            "en": "The speaker is speaking English. Transcribe the spoken English words verbatim in English. Do not translate.",
            "es": "The speaker is speaking Spanish from Spain. Transcribe the spoken Spanish words verbatim in Spanish. Do not translate.",
        }[language]

        try:
            result = client.audio.transcriptions.create(
                model='gpt-4o-transcribe',
                file=buf,
                language=language,
                prompt=transcription_prompt,
                temperature=0,
            )
            return JSONResponse({'transcript': result.text})
        except Exception as e:
            return JSONResponse({'error': f'transcription failed: {e}'}, status_code=500)
