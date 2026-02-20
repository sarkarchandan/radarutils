"""
radaruploadpre.py
-----------------
Executes dataset upload to RADAR with state management.

Dataset Schema - Pre-Publish
--------------
Specimen_Code | RADAR_Dataset_ID | RADAR_Dataset_Title | Taxonomy_Code |
Num_Uploaded_Files

Pre-Publish Objectives:
    * Plug in a metadata spreadsheet to AntScanData and let it make an iterator,
    which yields files directory, files stub and domain-specific metadata for
    each smaple.
    * Instantiate RADARClient with an URI to the RADAR api endpoint, which
    handles the authentication with the api endpoint.
    * Query for workspace id by name.
    * Create dataset payload with workspace id and domain-specific metadata.
    * Create dataset with the payload and record dataset id, dataset title and
    taxonomy code.
    * Upload file with previously obtained files directory, files stub, dataset
    id and obtain the upload result
    * Record number of files uploaded for the dataset.
***** Design in such a way that upon encountering any irrecoverable situation
current state is persisted.
"""
import logging
from pathlib import Path
import sys
import time
import traceback
from typing import Dict, List, Any, Tuple
import pandas as pd
import radarutils as ru
from tqdm import tqdm

###############################################################################
#NOTE: Static configuration items need to be set before execution
LOGGER = logging.getLogger(__name__)
LOG_NAME = "antscan_dataset_update_trial.log"
METADATA = "antscan_dataset_update_test_samples.xlsx"
ANTSCAN_UPLOAD_RECORD = "antscan_dataset_update_trial.xlsx"
RADAR_URI = "https://www.radar-service.eu"
WORKSPACE_NAME = "ANTSCAN"
###############################################################################

def upload_antscan_radar(metadata: str, logger: logging.Logger) -> None:
    asd = ru.AntScanData(metadata=metadata)
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    ok, wsp_id = client.query_workspace_with(title=WORKSPACE_NAME, logger=logger)
    if not ok:
        logger.info(f"could not query workspace: {WORKSPACE_NAME}, aborting")
        return
    # Prepare state management
    state: Dict[str, List[str]] = {
        "Specimen_Code": [],
        "RADAR_Dataset_ID": [],
        "RADAR_Dataset_Title": [],
        "Taxonomy_Code": [],
        "Num_Uploaded_Files": []
    }
    total_files = 0
    print(f"Starting dataset creation")
    try:
        for files_dir, files_stub, dsm in tqdm(iter(asd), total=asd.length):
            ds_payload: Dict[str, Any] = client.dataset_payload_with(
                    wsp_id=wsp_id, dsm=dsm)
            ok, ds_id, ds_title = client.create_dataset_with(
                    payload=ds_payload, logger=logger)
            if ok:
                state["Specimen_Code"].append(ds_title.split("-")[0])
                state["RADAR_Dataset_ID"].append(ds_id)
                state["RADAR_Dataset_Title"].append(ds_title)
                state["Taxonomy_Code"].append(ds_title.split("-")[-1])
                result: List[Tuple[bool, str]] = client.upload_files_from(
                        files_dir=files_dir,
                        files_stub=files_stub,
                        to=ds_id,
                        logger=logger)
                num_files: List[int] = list(
                        map(lambda item: 1 if item[0] else 0, result))
                logger.info(
                        f"uploaded {sum(num_files)} files to dataset: [{ds_id}:{ds_title}]")
                state["Num_Uploaded_Files"].append(sum(num_files) if len(num_files) > 0 else 0)
                total_files += sum(num_files)
    except Exception:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
    finally:
        state_df = pd.DataFrame.from_dict(state)
        state_df.to_excel(ANTSCAN_UPLOAD_RECORD, index=False)
        message = f"created {len(state_df)} datasets, uploaded {total_files} files."
        logger.info(message)
        print(message.capitalize())


if __name__ == "__main__":
    start: float = time.time()
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    upload_antscan_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
    end: float = time.time()
    print(f"Elapsed time(Hrs): {(end - start)/3600}")
