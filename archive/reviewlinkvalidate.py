"""
reviewlinkvalidate.py
------------------
Validates external review links created by RADAR.
"""
import logging
from pathlib import Path
import sys
import traceback
from typing import Dict, List
from tqdm import tqdm
import pandas as pd
from radarutils import validate_public_review_url

###############################################################################
#NOTE: Static configuration items need to be set before execution
LOGGER = logging.getLogger(__name__)
LOG_NAME = "antscan_upload_review_links_validation.log"
METADATA = "antscan_upload_pre_publish_review_links_draft.xlsx"
ANTSCAN_UPLOAD_RECORD = "antscan_upload_pre_publish_review_links_validated.xlsx"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
REVIEW_URL_DE_KEY = "Review_URL_DE"
REVIEW_URL_EN_KEY = "Review_URL_EN"
###############################################################################
DATASET_TITLE_KEY
def validate_review_links_radar(metadata: str, logger: logging.Logger) -> None:
    review_candidates: Dict[str, List[str]] = pd.read_excel(
            metadata, na_filter=True).to_dict(orient="list")
    review_candidates["Validated"] = []
    print(f"Starting review links validation.")
    try:
        for ds_title, url_de, url_en in tqdm(
                zip(
                    review_candidates[DATASET_TITLE_KEY],
                    review_candidates[REVIEW_URL_DE_KEY],
                    review_candidates[REVIEW_URL_EN_KEY]),
                total=len(review_candidates[DATASET_TITLE_KEY])):
            ok_de = validate_public_review_url(url=url_de)
            ok_en = validate_public_review_url(url=url_en)
            if not ok_de or not ok_en:
                logger.info(f"could not validate review links for dataset: {ds_title}")
            else:
                logger.info(f"validated review links for dataset: {ds_title}")
            review_candidates["Validated"].append("YES" if ok_de and ok_en else "NO")
    except Exception as exc:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
    finally:
        val_df = pd.DataFrame.from_dict(review_candidates)
        val_df.to_excel(ANTSCAN_UPLOAD_RECORD, index=False)
        message = f"validated review links for {len(val_df)} datasets."
        logger.info(message)
        print(message.capitalize())


if __name__ == "__main__":
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    validate_review_links_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
