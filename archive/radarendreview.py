"""
radarendreview.py
------------------
End review dataset.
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
LOG_NAME = "antscan_endreview_chunk6.log"
METADATA = "antscan_upload_pre_publish_dois_out_chunk6.xlsx"
RADAR_URI = "https://www.radar-service.eu"
DATASET_ID_KEY = "RADAR_Dataset_ID"
DATASET_TITLE_KEY = "RADAR_Dataset_Title"
DOI_STUB = "https://dx.doi.org/"
###############################################################################
def end_review_antscan_radar(metadata: str, logger: logging.Logger) -> None:
    upload_md: Dict[str, List[str]] = pd.read_excel(
            metadata, na_filter=True).to_dict(orient="list")
    client = ru.RADARClient(uri=RADAR_URI, logger=logger)
    print(f"Starting to end review datasets")
    try:
        for ds_id, ds_title in tqdm(zip(
            upload_md[DATASET_ID_KEY],
            upload_md[DATASET_TITLE_KEY]),
            total=len(upload_md[DATASET_ID_KEY])):
            endreviewok = client.end_review_dataset_with(ds_id=ds_id, logger=logger)
            if endreviewok:
                print(f"Ended review for [{ds_id} : {ds_title}]")
            else:
                print(f"Could not end review for [{ds_id} : {ds_title}]")
    except KeyboardInterrupt:
        message = "aborted by user, state persisted."
        logger.info(message)
        print(message)
        return
    except ConnectionError:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered network issue, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    except Exception as exc:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
        print(message)
        return
    message = f"processed {len(upload_md[DATASET_ID_KEY])} datasets."
    logger.info(message)
    print(message.capitalize())


if __name__ == "__main__":
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    end_review_antscan_radar(metadata=METADATA, logger=LOGGER)
    LOGGER.removeHandler(handler)
    handler.close()
