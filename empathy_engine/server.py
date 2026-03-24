from __future__ import annotations

import html
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import time
from urllib.parse import parse_qs, urlparse

from .synthesizer import synthesize_to_file


OUTPUT_DIR = Path("outputs")


def render_page(
    *,
    text: str = "",
    message: str = "",
    audio_path: str = "",
    emotion: str = "",
    intensity: str = "",
    profile_summary: str = "",
) -> bytes:
    safe_text = html.escape(text)
    safe_message = html.escape(message)
    safe_emotion = html.escape(emotion)
    safe_intensity = html.escape(intensity)
    safe_profile = html.escape(profile_summary)
    player = (
        f'<audio controls src="/{audio_path}"></audio>'
        if audio_path
        else '<div class="placeholder">Your generated audio will appear here.</div>'
    )
    details = ""
    if emotion:
        details = (
            f"<p><strong>Emotion:</strong> {safe_emotion}</p>"
            f"<p><strong>Intensity:</strong> {safe_intensity}</p>"
            f"<p><strong>Voice profile:</strong> {safe_profile}</p>"
        )

    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Empathy Engine</title>
  <style>
    :root {{
      --bg: #f5efe6;
      --panel: #fffaf2;
      --ink: #182126;
      --accent: #d96c3d;
      --accent-soft: #ffd8c6;
      --border: #e8d6c7;
    }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background:
        radial-gradient(circle at top left, #fff7e7 0, transparent 38%),
        linear-gradient(135deg, #f5efe6, #f2e1d2);
      color: var(--ink);
    }}
    .shell {{
      max-width: 880px;
      margin: 48px auto;
      background: rgba(255, 250, 242, 0.96);
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 32px;
      box-shadow: 0 16px 40px rgba(78, 49, 37, 0.12);
    }}
    h1 {{
      margin-top: 0;
      font-size: 2.4rem;
    }}
    p {{
      line-height: 1.55;
    }}
    textarea {{
      width: 100%;
      min-height: 180px;
      border-radius: 18px;
      border: 1px solid var(--border);
      padding: 18px;
      font: inherit;
      background: #fffdf9;
      box-sizing: border-box;
    }}
    button {{
      margin-top: 16px;
      background: var(--accent);
      color: white;
      border: none;
      border-radius: 999px;
      padding: 12px 20px;
      font: inherit;
      cursor: pointer;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      gap: 24px;
      margin-top: 24px;
    }}
    .card {{
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 20px;
      background: white;
    }}
    .notice {{
      background: var(--accent-soft);
      border-radius: 14px;
      padding: 12px 14px;
      margin-bottom: 16px;
    }}
    .placeholder {{
      padding: 24px;
      border-radius: 16px;
      border: 1px dashed var(--border);
      color: #6d635a;
    }}
    audio {{
      width: 100%;
      margin-top: 10px;
    }}
    @media (max-width: 760px) {{
      .shell {{
        margin: 20px;
        padding: 20px;
      }}
      .grid {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <main class="shell">
    <h1>The Empathy Engine</h1>
    <p>Paste a message and the engine will detect its emotional tone, scale the intensity, and synthesize a WAV file with a more human delivery.</p>
    {f'<div class="notice">{safe_message}</div>' if message else ''}
    <form method="post" action="/generate">
      <textarea name="text" placeholder="Type something like: We are thrilled to share the great news!">{safe_text}</textarea>
      <button type="submit">Generate Audio</button>
    </form>
    <section class="grid">
      <div class="card">
        <h2>Playback</h2>
        {player}
      </div>
      <div class="card">
        <h2>Analysis</h2>
        {details or '<p>Run the engine to see the detected emotion and selected voice profile.</p>'}
      </div>
    </section>
  </main>
</body>
</html>
"""
    return body.encode("utf-8")


class EmpathyHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/outputs/"):
            return self._serve_file(parsed.path.lstrip("/"))

        body = render_page()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/generate":
            self.send_error(HTTPStatus.NOT_FOUND, "Route not found")
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(content_length).decode("utf-8")
        text = parse_qs(payload).get("text", [""])[0].strip()
        if not text:
            return self._respond_html(render_page(message="Please enter some text first."))

        filename = f"empathy_{int(time.time() * 1000)}.wav"
        output_path = OUTPUT_DIR / filename

        try:
            analysis, profile = synthesize_to_file(text, output_path)
            body = render_page(
                text=text,
                message="Audio generated successfully.",
                audio_path=output_path.as_posix(),
                emotion=analysis.label,
                intensity=str(analysis.intensity),
                profile_summary=(
                    f"rate {profile.rate_pct:+d}%, "
                    f"pitch {profile.pitch_pct:+d}%, "
                    f"volume {profile.volume_pct}%"
                ),
            )
            self._respond_html(body)
        except Exception as exc:  # pragma: no cover - interactive path
            self._respond_html(render_page(text=text, message=f"Generation failed: {exc}"))

    def _serve_file(self, relative_path: str) -> None:
        file_path = Path(relative_path)
        if not file_path.exists() or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Audio file not found")
            return

        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _respond_html(self, body: bytes) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8000), EmpathyHandler)
    print("Empathy Engine demo running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
