"""
reviewdataset.py
------------------
Generates review links for uploaded datasets.

Dataset Schema - Reviewable Datasets
--------------
Specimen_Code | RADAR_Dataset_ID | RADAR_Dataset_Title | Taxonomy_Code |
Num_Uploaded_files | Review_URL_en | Review_URL_de
"""
import logging
from pathlib import Path
import sys
import traceback
from typing import Dict, List
from tqdm import tqdm
import pandas as pd
import radarutils as ru

###############################################################################
#NOTE: Static configuration items need to be set before execution
LOGGER = logging.getLogger(__name__)
LOG_NAME = "antscan_upload_pre_publish_review_revision2.log"
METADATA = "antscan_upload_pre_publish_review_revision2.xlsx"
ANTSCAN_REVIEW_RECORD = "antscan_upload_pre_publish_review_links_revision2.xlsx"
RADAR_URI = "https://www.radar-service.eu"
DATASET_ID_KEY = "RADAR_Dataset_ID"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
###############################################################################

def review_dataset_radar(metadata: str, logger: logging.Logger) -> None:
    review_candidates: Dict[str, List[str]] = pd.read_excel(
            metadata, na_filter=True).to_dict(orient="list")
    review_candidates["Review_URL_DE"] = []
    review_candidates["Review_URL_EN"] = []
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    print(f"Starting to push datasets in REVIEW state.")
    try:
        for ds_id, ds_title in tqdm(
                zip(review_candidates[DATASET_ID_KEY], review_candidates[DATASET_TITLE_KEY]),
                total=len(review_candidates[DATASET_ID_KEY])):
            ok, review_token = client.start_review_dataset_with(ds_id=ds_id, logger=logger)
            if ok:
                logger.info(f"pushed dataset {ds_id}-{ds_title} to REVIEW state")
                review_candidates["Review_URL_DE"].append(
                        f"https://radar.kit.edu/radar/de/dataset/{ds_id}?token={review_token}")
                review_candidates["Review_URL_EN"].append(
                        f"https://radar.kit.edu/radar/en/dataset/{ds_id}?token={review_token}")
            else:
                review_candidates["Review_URL_DE"].append("Review URL could not be retrieved")
                review_candidates["Review_URL_EN"].append("Review URL coild not be retrieved")
    except Exception as exc:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
    finally:
        rvw_df = pd.DataFrame.from_dict(review_candidates)
        rvw_df.to_excel(ANTSCAN_REVIEW_RECORD, index=False)
        message = f"pushed {len(rvw_df)} datasets to review."
        logger.info(message)
        print(message.capitalize())


if __name__ == "__main__":
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    review_dataset_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
