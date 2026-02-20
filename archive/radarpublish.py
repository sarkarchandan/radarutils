"""
radaruploadpost.py
------------------
Publishes datasets to RADAR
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
LOG_NAME = "antscan_publish_chunk6.log"
METADATA = "antscan_upload_pre_publish_dois_out_chunk6.xlsx"
ANTSCAN_PUBLISH_RECORD = "antscan_publish_chunk6.xlsx"
RADAR_URI = "https://www.radar-service.eu"
DATASET_ID_KEY = "RADAR_Dataset_ID"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
DOI_STUB = "https://dx.doi.org/"
###############################################################################
def persist_state(state: Dict[str, List[str]]) -> None:
    pdf = pd.DataFrame.from_dict(state)
    pdf.to_excel(ANTSCAN_PUBLISH_RECORD, index=False)
    print(f"State persisted to {ANTSCAN_PUBLISH_RECORD}")

def is_dataset_published(ds_id: str, client: ru.RADARClient, logger: logging.Logger, wait_sec: int = 10, timeout_min: int = 30) -> bool:
    """Check if the dataset is published in RADAR"""
    published: bool = client.check_if_dataset_published(ds_id=ds_id, logger=logger)
    wait_acc = 0
    while not published:
        wait_acc += wait_sec
        if wait_acc > timeout_min * 60:
            return False
        time.sleep(wait_sec)
        published = client.check_if_dataset_published(ds_id=ds_id, logger=logger)
    return True

def publish_antscan_radar(metadata: str, logger: logging.Logger) -> None:
    upload_md: Dict[str, List[str]] = pd.read_excel(
            metadata, na_filter=True).to_dict(orient="list")
    # State management
    pub_state: Dict[str, List[str]] = {}
    pub_state["Dataset_ID"] = []
    pub_state["Dataset_Title"] = []
    pub_state["Published"] = []
    pub_state["DOI"] = []
    pub_state["DOI_URL"] = []
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    print(f"Starting to publish datasets")
    try:
        for ds_id, ds_title in tqdm(zip(upload_md[DATASET_ID_KEY], upload_md[DATASET_TITLE_KEY]),total=len(upload_md[DATASET_ID_KEY])):
            pub_state["Dataset_ID"].append(ds_id)
            pub_state["Dataset_Title"].append(ds_title)
            ok = client.publish_dataset_with(ds_id=ds_id, logger=logger)
            if ok:    
                pub_checked: bool = is_dataset_published(ds_id=ds_id, client=client, logger=logger, wait_sec=10, timeout_min=30)
                if pub_checked:
                    pub_state["Published"].append("Yes")
                    doi: Optional[str] = client.get_doi_for_dataset_with(ds_id=ds_id, logger=logger)
                    if doi:
                        pub_state["DOI"].append(doi)
                        pub_state["DOI_URL"].append(DOI_STUB + doi)
                        logger.info(f"published dataset and fetched DOI: [{ds_id} : {ds_title}]")
                    else:
                        pub_state["DOI"].append("NA")
                        pub_state["DOI_URL"].append("NA")
                        logger.info(
                            f"published dataset but could not fetch DOI: [{ds_id} : {ds_title}]")
                else:
                    pub_state["Published"].append("No")
                    pub_state["DOI"].append("NA")
                    pub_state["DOI_URL"].append("NA")
                    logger.info(f"could not publish dataset: [{ds_id} : {ds_title}]")
            else:
                pub_state["Published"].append("No")
                pub_state["DOI"].append("NA")
                pub_state["DOI_URL"].append("NA")
                logger.info(f"could not publish dataset: [{ds_id} : {ds_title}]")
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
        message = f"encountered network issue, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    except Exception as exc:
        persist_state(pub_state)
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    persist_state(pub_state)
    message = f"published {len(upload_md[DATASET_ID_KEY])} datasets."
    logger.info(message)
    print(message.capitalize())


if __name__ == "__main__":
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    publish_antscan_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
