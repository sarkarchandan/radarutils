"""
mdvalidate.py
-------------
Validates metadata spreadsheet for missing data discovery.
"""
from radarutils import AntScanData

if __name__ == "__main__":
    asd = AntScanData(metadata="antscan_metadata.xlsx")
    asd.validate(out="antscan_metadata_val.xlsx")
