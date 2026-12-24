"""Load the spreadsheet libraries only for operations that actually read or write Excel."""
from pathlib import Path
import sys


def excel():
    try:
        import openpyxl
    except ModuleNotFoundError as exc:
        if exc.name not in {"openpyxl", "et_xmlfile"}:
            raise
        vendor = Path(__file__).resolve().parents[1] / "assets" / "workbook"
        for name in ("et_xmlfile-2.0.0-py3-none-any.whl", "openpyxl-3.1.5-py2.py3-none-any.whl"):
            wheel = vendor / name
            if wheel.is_file() and str(wheel) not in sys.path:
                sys.path.append(str(wheel))
        import openpyxl
    return openpyxl
