"""Repack DESClogik XLSX exports whose zip entry names have non-standard case."""
import sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
fix = {"[content_types].xml": "[Content_Types].xml", "xl/sharedstrings.xml": "xl/sharedStrings.xml"}
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for n in zi.namelist():
        zo.writestr(fix.get(n, n), zi.read(n))
