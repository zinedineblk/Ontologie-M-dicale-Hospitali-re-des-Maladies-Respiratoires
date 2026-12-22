"""
Lightweight HTTP Web Server for the Hospital Respiratory Ontology Prototype.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from src.ontology_manager import OntologyManager
from src.diagnostic_engine import DiagnosticEngine, PatientInput
from src.sparql_queries import PRESET_SPARQL_QUERIES

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_INDEX = ROOT_DIR / "static" / "index.html"
STATIC_GSAP = ROOT_DIR / "static" / "vendor" / "gsap.min.js"


def create_handler(om: OntologyManager, engine: DiagnosticEngine):
    class HospitalRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args) -> None:
            # Keep console clean during interactive runs
            pass

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                html = STATIC_INDEX.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            if parsed.path == "/static/vendor/gsap.min.js" and STATIC_GSAP.exists():
                js = STATIC_GSAP.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(js)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(js)
                return

            if parsed.path == "/api/bootstrap":
                payload = {
                    "metrics": om.get_metrics(),
                    "symptoms": om.get_concepts_by_category("Symptom"),
                    "risk_factors": om.get_concepts_by_category("RiskFactor"),
                    "diseases": [asdict(d) for d in sorted(om.diseases.values(), key=lambda x: x.label_fr)],
                    "patients": om.patients,
                    "sparql_presets": PRESET_SPARQL_QUERIES,
                }
                self._send_json(payload)
                return

            if parsed.path == "/api/graph":
                qs = parse_qs(parsed.query)
                focus = qs.get("disease", [None])[0]
                self._send_json(om.get_knowledge_graph(focus_disease=focus))
                return

            self._send_json({"error": "Not found"}, status=404)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON body"}, status=400)
                return

            if parsed.path == "/api/diagnose":
                inp = PatientInput(
                    symptoms=body.get("symptoms", []),
                    risk_factors=body.get("risk_factors", []),
                    age=body.get("age"),
                    temperature=body.get("temperature"),
                    spo2=body.get("spo2"),
                    patient_name=body.get("patient_name", "Patient Consultation"),
                )
                result = engine.diagnose(inp)
                self._send_json(result)
                return

            if parsed.path == "/api/sparql":
                query = body.get("query", "")
                try:
                    res = om.execute_sparql(query)
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            self._send_json({"error": "Not found"}, status=404)

    return HospitalRequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8080) -> None:
    om = OntologyManager()
    engine = DiagnosticEngine(om)
    server = ThreadingHTTPServer((host, port), create_handler(om, engine))
    print(f"MediOnto RCR Web Server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()
