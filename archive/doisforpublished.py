"""extract_dois.py
------------------
Extract pre-publish DOIs for uploaded datasets to RADAR

Dataset Schema - Pre-publish DOIs
--------------
Specimen_Code | RADAR_Dataset_ID | RADAR_Dataset_Title | Taxonomy_Code |
Num_Uploaded_files | Review_URL_DE | Review_URL_EN | Validated | Persistent-ID_DOI | URL
"""
import logging
from pathlib import Path
import sys
import time
import traceback
from typing import Dict, List, Optional
from tqdm import tqdm
import pandas as pd
from requests.exceptions import ConnectionError
import radarutils as ru

###############################################################################
#NOTE: Static configuration items need to be set before execution
LOGGER = logging.getLogger(__name__)
LOG_NAME = "antscan_radar_dois_final.log"
METADATA = "antscan_upload_pre_publish_dois_out.xlsx"
ANTSCAN_PUBLISH_RECORD = "antscan_published_dois_final.xlsx"
RADAR_URI = "https://www.radar-service.eu"
DATASET_ID_KEY = "RADAR_Dataset_ID"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
DOI_STUB = "https://dx.doi.org/"
###############################################################################
def persist_state(state: Dict[str, List[str]]) -> None:
    pdf = pd.DataFrame.from_dict(state)
    pdf.to_excel(ANTSCAN_PUBLISH_RECORD, index=False)
    print(f"State persisted to {ANTSCAN_PUBLISH_RECORD}")

def doi_antscan_radar(metadata: str, logger: logging.Logger) -> None:
    upload_md: Dict[str, List[str]] = pd.read_excel(
            metadata, na_filter=True).to_dict(orient="list")
    # State management
    pub_state: Dict[str, List[str]] = {}
    pub_state["Dataset_ID"] = []
    pub_state["Dataset_Title"] = []
    pub_state["DOI"] = []
    pub_state["DOI_URL"] = []
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    print(f"Starting to extract dois")
    try:
        for ds_id, ds_title in tqdm(zip(
            upload_md[DATASET_ID_KEY],
            upload_md[DATASET_TITLE_KEY]),
            total=len(upload_md[DATASET_ID_KEY])):
            pub_state["Dataset_ID"].append(ds_id)
            pub_state["Dataset_Title"].append(ds_title)
            doi: Optional[str] = client.get_doi_for_dataset_with(ds_id=ds_id, logger=logger)
            if doi:
                pub_state["DOI"].append(doi)
                pub_state["DOI_URL"].append(DOI_STUB + doi)
                logger.info(f"fetched DOI: [{ds_id} : {ds_title}]")
            else:
                pub_state["DOI"].append("NA")
                pub_state["DOI_URL"].append("NA")
                logger.info(f"could not fetch DOI: [{ds_id} : {ds_title}]")
    except KeyboardInterrupt:
        persist_state(pub_state)
        message = "aborted by user, state persisted."
        logger.info(message)
        print(message)
        return
    except ConnectionError:
        persist_state(pub_state)
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered connection error, abort:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    except Exception as exc:
        persist_state(pub_state)
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered exception, abort:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    persist_state(pub_state)
    message = f"extracted dois for {len(upload_md[DATASET_ID_KEY])} datasets."
    logger.info(message)
    print(message.capitalize())


if __name__ == "__main__":
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    doi_antscan_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
