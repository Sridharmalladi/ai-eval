"""HTTP fixtures for browser acceptance. These are not AI model evaluations."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIMENSIONS = [
    "correctness",
    "relevance",
    "completeness",
    "clarity",
    "instruction_following",
]


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self.respond(200, {"status": "ok"})
        if self.headers.get("Authorization") != "Bearer ci-test-key":
            return self.respond(401, {"error": "Test key required"})
        if self.path.endswith("/key"):
            return self.respond(200, {"data": {"limit_remaining": 1}})
        if self.path.endswith("/models"):
            return self.respond(
                200,
                {
                    "data": [
                        {
                            "id": ident,
                            "name": name,
                            "context_length": 200000,
                            "architecture": {
                                "input_modalities": ["text"],
                                "output_modalities": ["text"],
                            },
                            "supported_parameters": [
                                "structured_outputs",
                                "response_format",
                            ]
                            if ident == "mock/judge"
                            else ["max_tokens"],
                            "pricing": {
                                "prompt": "0.0000001",
                                "completion": "0.0000001",
                            },
                        }
                        for ident, name in [
                            ("mock/clear", "Test fixture: clear answer"),
                            ("mock/incomplete", "Test fixture: incomplete answer"),
                            ("mock/judge", "Test fixture: reviewer"),
                        ]
                    ]
                },
            )
        return self.respond(404, {"error": "Unknown test endpoint"})

    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer ci-test-key":
            return self.respond(401, {"error": "Test key required"})
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["model"] == "mock/judge":
            source = json.loads(body["messages"][-1]["content"])
            answer = source["answer"]
            incomplete = "not sure" in answer
            content = json.dumps(
                {
                    "summary": "Browser-test fixture judgment, not a real model score.",
                    "criteria": [
                        {
                            "criterion": criterion,
                            "score": 1 if incomplete else 4,
                            "reason": "Deterministic fixture used to verify the evaluation interface.",
                            "evidence": answer[:150],
                        }
                        for criterion in DIMENSIONS
                    ],
                    "suggestions": ["Include the missing information."]
                    if incomplete
                    else [],
                }
            )
        else:
            content = (
                "I am not sure."
                if body["model"] == "mock/incomplete"
                else "4 notebooks at $3 cost $12. 3 pens at $2 cost $6. The total is $18."
            )
        return self.respond(
            200,
            {
                "id": "browser-test-generation",
                "model": body["model"],
                "provider": "local-test-fixture",
                "usage": {"cost": 0.00001},
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            },
        )

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 18080), Handler).serve_forever()
