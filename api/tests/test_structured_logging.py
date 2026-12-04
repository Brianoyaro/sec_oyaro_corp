import importlib
import json
import logging

JsonFormatter = importlib.import_module("api.services.structured_logging").JsonFormatter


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
