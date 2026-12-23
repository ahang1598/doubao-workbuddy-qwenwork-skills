"""Preserve carriage returns emitted by the standard-library worksheet writer."""
from pathlib import Path
from zipfile import ZIP64_LIMIT, ZipFile


class WorksheetArchive(ZipFile):
    def write(self, filename, arcname=None, compress_type=None, compresslevel=None):
        if arcname and arcname.startswith('xl/worksheets/') and arcname.endswith('.xml'):
            replacement = b'&#13;'
            needs_zip64 = Path(filename).stat().st_size * len(replacement) > ZIP64_LIMIT
            with open(filename, 'rb') as source, self.open(arcname, 'w', force_zip64=needs_zip64) as output:
                for chunk in iter(lambda: source.read(64 * 1024), b''):
                    output.write(chunk.replace(b'\r', replacement))
        else:
            super().write(filename, arcname, compress_type, compresslevel)
