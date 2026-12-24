"""Read back the browser's published page independently of its launcher lifetime."""
from hashlib import sha256
from io import BytesIO
import subprocess
from time import monotonic, sleep


def check_page(raw, paragraphs):
    from pypdf import PdfReader
    book = PdfReader(BytesIO(raw))
    if len(book.pages) != 1:
        raise ValueError("PDF 实排页数与一页要求不符。")
    page = book.pages[0]
    if "".join(page.extract_text().split()) != "".join("".join(paragraphs).split()):
        raise ValueError("PDF 的正文与已选短稿不同。")
    if abs(float(page.mediabox.width) - 595.28) > 2 or abs(float(page.mediabox.height) - 841.89) > 2:
        raise ValueError("实际纸张与 A4 不符。")


def wait_for_page(command, pdf, paragraphs, timeout=30):
    from pypdf.errors import PyPdfError
    # The caller owns this new output path and uses a dedicated browser profile.
    if pdf.exists():
        raise ValueError("本次排印的暂存文件已存在。")
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = monotonic() + timeout
    seen = None
    problem = "浏览器尚未交回完整 PDF。"
    try:
        while monotonic() < deadline:
            try:
                raw = pdf.read_bytes()
                if raw.rstrip().endswith(b"%%EOF"):
                    digest = sha256(raw).digest()
                    if digest != seen:
                        seen = digest
                        try:
                            check_page(raw, paragraphs)
                        except (ValueError, PyPdfError) as exc:
                            problem = str(exc)
                        else:
                            return
            except (FileNotFoundError, PermissionError):
                pass
            if process.poll() not in (None, 0):
                break
            if process.poll() is not None and seen:
                break
            sleep(0.2)
        raise ValueError(problem)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
