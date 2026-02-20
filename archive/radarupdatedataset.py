"""
radarupdatedataset.py
-----------------
Executes dataset update to RADAR with state management.

Dataset Schema - Pre-Publish
--------------
Specimen_Code | RADAR_Dataset_ID | RADAR_Dataset_Title | Taxonomy_Code
"""
import logging
from pathlib import Path
import sys
import time
import traceback
from typing import Dict, List, Any, Tuple, Optional
import pandas as pd
import radarutils as ru
from tqdm import tqdm

###############################################################################
#NOTE: Static configuration items need to be set before execution
LOGGER = logging.getLogger(__name__)
LOG_NAME = "antscan_metadata_update.log"
METADATA = "antscan_metadata.xlsx"
UPLOAD_RECORD = "antscan_upload_pre_publish_dois.xlsx"
ANTSCAN_UPDATE_RECORD = "antscan_upload_pre_publish_dois_out.xlsx"
RADAR_URI = "https://www.radar-service.eu"
WORKSPACE_NAME = "ANTSCAN"
SPECIMEN_KEY = "Specimen_Code"
DATASET_ID_KEY = "RADAR_Dataset_ID"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
DOI_STUB = "https://dx.doi.org/"
###############################################################################

def update_antscan_radar(metadata: str, upload_record: str, logger: logging.Logger) -> None:
    update_candidates: Dict[str, List[str]] = pd.read_excel(upload_record, na_filter=True).to_dict(
            orient="list")
    asd = ru.AntScanData(metadata=metadata)
    # Prepare state management
    update_state: Dict[str, List[str]] = {
        "Specimen_Code": [],
        "RADAR_Dataset_ID": [],
        "RADAR_Dataset_Title": [],
        "Updated": [],
        "DOI": [],
        "DOI_URL": [],
        "Review_URL_DE": [],
        "Review_URL_EN": []
    }
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    print(f"Starting to update datasets...")
    wspok, wsp_id = client.query_workspace_with(title=WORKSPACE_NAME, logger=logger)
    if not wspok:
        logger.info(f"could not query workspace: {WORKSPACE_NAME}, aborting")
        return
    try:
        for specimen, ds_id, ds_title in tqdm(
                zip(
                    update_candidates[SPECIMEN_KEY],
                    update_candidates[DATASET_ID_KEY],
                    update_candidates[DATASET_TITLE_KEY]),
                total=len(update_candidates[DATASET_ID_KEY])):
            dataset = client.get_dataset_with(ds_id=ds_id, logger=logger)
            update_state["Specimen_Code"].append(specimen)
            update_state["RADAR_Dataset_ID"].append(ds_id)
            update_state["RADAR_Dataset_Title"].append(ds_title)
            dsm: Dict[str, Any] = asd[specimen]
            newpayload: Dict[str, Any] = client.modified_dataset_payload_with(wsp_id=wsp_id, ds_id=ds_id, dsm=dsm)
            endreviewok = client.end_review_dataset_with(ds_id=ds_id, logger=logger)
            if endreviewok:
                updatedsok, _, _ = client.update_dataset_with(ds_id=ds_id, newpayload=newpayload, logger=logger)
                if updatedsok:
                    update_state["Updated"].append("YES")
                    rereviewok, review_token = client.start_review_dataset_with(ds_id=ds_id, logger=logger)
                    if rereviewok:
                        doi: Optional[str] = client.get_doi_for_dataset_with(ds_id=ds_id, logger=logger)
                        if doi:
                            update_state["DOI"].append(doi)
                            update_state["DOI_URL"].append(DOI_STUB + doi)
                            update_state["Review_URL_DE"].append(
                                    f"https://radar.kit.edu/radar/de/dataset/{ds_id}?token={review_token}")
                            update_state["Review_URL_EN"].append(
                                    f"https://radar.kit.edu/radar/en/dataset/{ds_id}?token={review_token}")
                else:
                    update_state["Updated"].append("NO")
                    update_state["DOI"].append("NA")
                    update_state["DOI_URL"].append("NA")
                    update_state["Review_URL_DE"].append("NA")
                    update_state["Review_URL_EN"].append("NA")
            else:
                update_state["Updated"].append("NO")
                update_state["DOI"].append("NA")
                update_state["DOI_URL"].append("NA")
                update_state["Review_URL_DE"].append("NA")
                update_state["Review_URL_EN"].append("NA")
    except Exception as exc:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
    finally:
        state_df = pd.DataFrame.from_dict(update_state)
        state_df.to_excel(ANTSCAN_UPDATE_RECORD, index=False)
        message = f"updated {len(state_df)} datasets."
        logger.info(message)
        print(message.capitalize())


if __name__ == "__main__":
    start: float = time.time()
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    update_antscan_radar(metadata=METADATA, upload_record=UPLOAD_RECORD, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
    end: float = time.time()
    print(f"Elapsed time(Hrs): {(end - start)/3600}")
