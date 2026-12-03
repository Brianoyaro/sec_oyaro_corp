import importlib
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

JsonFormatter = importlib.import_module("structured_logging").JsonFormatter


def test_json_formatter_includes_service_and_request_dimensions():
    record = logging.LogRecord(
        name="platform-api",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="request completed",
        args=(),
        exc_info=None,
    )
    record.request_id = "request-123"
    record.status_code = 200

    entry = json.loads(JsonFormatter("platform-api").format(record))

    assert entry["service"] == "platform-api"
    assert entry["request_id"] == "request-123"
    assert entry["status_code"] == 200
