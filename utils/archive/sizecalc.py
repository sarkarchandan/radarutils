"""
sizecalc.py
-------------
Computes size of files(GB) for given number of specimens from metadata spreadsheet.
"""
from radarutils import AntScanData

if __name__ == "__main__":
    asd = AntScanData(metadata="antscan_metadata_revision5.xlsx")
    size: float = asd.get_upload_size_gb()
    print(f"Upload size(GB): {size}")
