"""
disk.py
-------
Encapsulates disk utilities for creating Datasets in RADAR.
"""
import os
from pathlib import Path
import glob
import subprocess
from subprocess import CompletedProcess
from typing import Dict, List
from utils.meta import Meta, Metadata
import pandas as pd

DATASET_RECORD = "tracking/dataset_record.xlsx"

def make_dataset_candidates_from(meta: Meta) -> None:
    state: Dict[str, List[str]] = {
        "Directory": [],
        "Dataset_ID": [],
        "Dataset_Title": [],
        "Files_To_Upload": [],
        "Dataset_Size": [],
        "Process": [],
        "Review_Link": [],
        "DOI": []
    }
    for item in os.listdir(meta.parent_directory):
        item_path = Path(meta.parent_directory).joinpath(item)
        if (item_path.is_dir()):
            count = len(meta.common_resources)
            for inc_ext in meta.include_extensions:
                files = glob.glob(f"{item_path.__str__()}/*.{inc_ext}")
                count += len(files)
            state["Directory"].append(item)
            species_key, ext_pro_key = item.split("_")[1], item.split("_")[2]
            title = meta.title.format(meta.specifications["species"][species_key], ext_pro_key)
            state["Dataset_ID"].append("NA")
            state["Dataset_Title"].append(title)
            state["Files_To_Upload"].append(str(count))
            cp: CompletedProcess = subprocess.run(
                ["du", "-sh", item_path.__str__()], check=True, capture_output=True, text=True)
            state["Dataset_Size"].append(cp.stdout.strip().split()[0])
            state["Process"].append("NO")
            state["Review_Link"].append("NA")
            state["DOI"].append("NA")
    state_df = pd.DataFrame.from_dict(state)
    state_df.to_excel(DATASET_RECORD, index=False)

if __name__ == "__main__":
    metadata = Metadata(file="meta/irradiation.yaml")
    payload = make_dataset_candidates_from(meta=metadata.content)