import base64
import gzip
import io
import zipfile

from team_amazon.amazon_read import AmazonReadError
from team_amazon.connectors import SpApiReportsClient
from team_amazon.connectors import SecretVaultProvider


def test_report_document_gzip_and_zip_decoding():
    payload = b"sku\tstatus\nSKU-1\tACTIVE\n"
    assert SpApiReportsClient._decode_report_document({"compressionAlgorithm": "GZIP"}, gzip.compress(payload)) == payload
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("report.tsv", payload)
    assert SpApiReportsClient._decode_report_document({"compressionAlgorithm": "ZIP"}, buf.getvalue()) == payload


def test_report_document_aes_cbc_decoding():
    from cryptography.hazmat.backends import default_backend
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    key = b"k" * 32
    iv = b"i" * 16
    payload = b"report-data"
    pad = 16 - (len(payload) % 16)
    padded = payload + bytes([pad]) * pad
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend()).encryptor()
    encrypted = encryptor.update(padded) + encryptor.finalize()
    document = {"encryptionDetails": {"key": base64.b64encode(key).decode(), "initializationVector": base64.b64encode(iv).decode()}}
    assert SpApiReportsClient._decode_report_document(document, encrypted) == payload


def test_fetch_latest_report_rows_downloads_and_normalizes_sku(monkeypatch):
    class FakeApi:
        def request_json(self, method, path, *, params=None):
            if path.endswith('/reports'):
                return {"reports": [{"reportId": "r1", "processingStatus": "DONE", "processingEndTime": "2026-12-10T10:00:00Z"}]}
            if '/reports/r1' in path:
                return {"reportId": "r1", "reportDocumentId": "d1"}
            if '/documents/d1' in path:
                return {"url": "https://reports.s3.amazonaws.com/doc", "compressionAlgorithm": "GZIP"}
            raise AssertionError(path)

    class Response:
        headers = {"Content-Length": "10"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self, _size=-1):
            value = gzip.compress(b"seller-sku\tstatus\nSKU-1\tACTIVE\n")
            if hasattr(self, "sent"): return b""
            self.sent = True
            return value

    monkeypatch.setattr("team_amazon.connectors.urllib.request.urlopen", lambda *args, **kwargs: Response())
    client = SpApiReportsClient()
    monkeypatch.setattr(client, "_sp_api", lambda: FakeApi())
    result = client.fetch_latest_report_rows(marketplace_id="market")
    assert result["status"] == "completed"
    assert result["items"] == [{"seller-sku": "SKU-1", "status": "ACTIVE", "sku": "SKU-1"}]


def test_reports_error_exposes_only_provider_status(monkeypatch):
    class FailingApi:
        def request_json(self, method, path, *, params=None):
            raise AmazonReadError("amazon_access_denied", 403)

    client = SpApiReportsClient()
    monkeypatch.setattr(client, "_sp_api", lambda: FailingApi())
    result = client.list_reports(marketplace_id="market")
    assert result == {
        "status": "amazon_access_denied", "reason": "SP-API Reports não respondeu.",
        "external_mutation": False, "observed_at": None, "provider_status": 403,
        "resolution_hint": {
            "code": "amazon_role_or_scope_required", "provider": "amazon_sp_api_reports",
            "required_roles": ["Report"],
            "next_action": "Review the SP-API app role, seller authorization, and marketplace scope before retrying.",
        },
    }


def test_reports_fetch_page_resumes_official_cursor_and_downloads_each_report(monkeypatch):
    class FakeApi:
        def request_json(self, method, path, *, params=None):
            assert method == "GET" and path.endswith("/reports")
            if params.get("nextToken") == "cursor-2":
                return {"reports": [{"reportId": "r2", "processingStatus": "DONE"}]}
            return {"reports": [{"reportId": "r1", "processingStatus": "DONE"}], "nextToken": "cursor-2"}

    client = SpApiReportsClient(SecretVaultProvider({
        "AMAZON_SP_API_REPORTS_ENABLED": "true",
        "AMAZON_SP_API_REPORT_TYPE": "GET_MERCHANT_LISTINGS_ALL_DATA",
    }))
    monkeypatch.setattr(client, "_sp_api", lambda: FakeApi())
    monkeypatch.setattr(client, "_rows_from_report", lambda report: {
        "status": "completed", "report_id": report["reportId"], "items": [{"sku": report["reportId"]}],
        "source": "amazon_sp_api_reports",
    })

    first = client.fetch_page(account_id="seller", marketplace_id="market")
    second = client.fetch_page(account_id="seller", marketplace_id="market", cursor=first["next_token"])
    assert first == {"items": [{"sku": "r1"}], "next_token": "cursor-2", "source": "amazon_sp_api_reports", "report_id": "r1"}
    assert second == {"items": [{"sku": "r2"}], "next_token": None, "source": "amazon_sp_api_reports", "report_id": "r2"}

