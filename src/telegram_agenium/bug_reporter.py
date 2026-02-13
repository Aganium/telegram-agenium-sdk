import os, json
from urllib.request import Request, urlopen

BUG_SERVER = os.environ.get("BUG_REPORT_URL", "http://130.185.123.153:3100")
BUG_TOKEN = os.environ.get("BUG_REPORT_TOKEN", "")


def report_bug(severity: str, error_type: str, error_code: str, message: str,
               service: str, stack_trace: str = "", context: dict = None):
    if not BUG_TOKEN:
        return
    try:
        data = json.dumps({
            "source": "agenium", "severity": severity, "errorType": error_type,
            "errorCode": error_code, "message": message, "stackTrace": stack_trace,
            "service": service, "version": "0.1.0",
            "context": context or {},
        }).encode()
        req = Request(f"{BUG_SERVER}/api/bug-reports", data=data,
                      headers={"Content-Type": "application/json",
                               "Authorization": f"Bearer {BUG_TOKEN}"})
        urlopen(req, timeout=5)
    except Exception:
        pass  # Fire and forget
