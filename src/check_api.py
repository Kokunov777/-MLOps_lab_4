"""Smoke-test контейнера/локального API: корректные и некорректные запросы."""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path

from common import ROOT


def call(base: str, path: str, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        base + path, data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(body)
        except json.JSONDecodeError:
            pass
        return error.code, body


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    sample = json.loads((ROOT / "sample_request.json").read_text(encoding="utf-8"))
    expected = json.loads((ROOT / "expected_predictions.json").read_text(encoding="utf-8"))
    checks = []

    status, health = call(args.base_url, "/health")
    checks.append({"name": "GET /health", "status": status, "ok": status == 200 and health.get("status") == "ok", "response": health})

    status, metadata = call(args.base_url, "/metadata")
    checks.append({"name": "GET /metadata", "status": status, "ok": status == 200 and "features" in metadata, "model_version": metadata.get("version") if status == 200 else None})

    status, result = call(args.base_url, "/predict", sample)
    same = status == 200 and result.get("predictions") == expected
    checks.append({"name": "POST /predict:(batch of 3)", "status": status, "ok": same, "predictions": result.get("predictions") if status == 200 else result, "expected": expected})

    status, body = call(args.base_url, "/predict", {"instances": [{"age": 39}]})
    checks.append({"name": "POST /predict: missing features", "status": status, "ok": status == 422, "detail": body.get("detail") if isinstance(body, dict) else body})

    status, body = call(args.base_url, "/predict", {"instances": []})
    checks.append({"name": "POST /predict: empty batch", "status": status, "ok": status == 422, "detail": body.get("detail") if isinstance(body, dict) else body})

    extra_row = dict(sample["instances"][0])
    extra_row["extra_field"] = 1
    status, body = call(args.base_url, "/predict", {"instances": [extra_row]})
    checks.append({"name": "POST /predict: extra field", "status": status, "ok": status == 422, "detail": body.get("detail") if isinstance(body, dict) else body})

    wrong_row = dict(sample["instances"][0])
    wrong_row["age"] = "not-a-number"
    status, body = call(args.base_url, "/predict", {"instances": [wrong_row]})
    checks.append({"name": "POST /predict: wrong numeric type", "status": status, "ok": status == 422, "detail": body.get("detail") if isinstance(body, dict) else body})

    status, body = call(args.base_url, "/predict", {"instances": [sample["instances"][0]]})
    checks.append({"name": "POST /predict: single valid row", "status": status, "ok": status == 200 and len(body.get("predictions", [])) == 1, "predictions": body.get("predictions") if status == 200 else body})

    failed = [c["name"] for c in checks if not c["ok"]]
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "api_check_results.json").write_text(
        json.dumps({"base_url": args.base_url, "checks": checks, "failed": failed}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    for check in checks:
        print(("PASS" if check["ok"] else "FAIL"), check["name"], "->", check["status"])
    if failed:
        raise SystemExit("Не прошли проверки: " + ", ".join(failed))
    print("PASS: все проверки API пройдены; ответы совпадают с экспортированной моделью")


if __name__ == "__main__":
    main()
