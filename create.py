"""
create.py
---------
Encapsulates implementations for creating RADAR Datasets.
"""
import glob
import logging
from pathlib import Path
import sys
import time
import traceback
from typing import List, Optional
import pandas as pd
from tqdm import tqdm
from utils.client import RADARClient
from utils.meta import Meta, Metadata
from utils.models import create_dataset_model

####################################################################################################
LOGGER = logging.getLogger(__name__)
LOG_NAME = "tracking/radar_processing_trial.log"
DATASET_RECORD = "tracking/dataset_record.xlsx"
RADAR_URI = "https://www.radar-service.eu"
####################################################################################################

def query_workspace(client: RADARClient, name: str, logger: logging.Logger) -> Optional[str]:
    ok, wsp_id = client.query_workspace_with(title=meta.workspace, logger=logger)
    if not ok:
        logger.info(f"could not query workspace: {meta.workspace}, aborting")
        return None
    logger.info(f"queried workspace: [{meta.workspace}: {wsp_id}]")
    return wsp_id

def create_dataset(
        record: pd.DataFrame,
        meta: Meta,
        workspace_id: str,
        logger: logging.Logger) -> pd.DataFrame:
    candidates: pd.DataFrame = record[record["Process"] == "YES"]
    candidates = candidates.reset_index()
    logger.info(f"processing {len(candidates)} directories")
    try:
        for idx in tqdm(range(len(candidates)), total=len(candidates)):
            directory = str(candidates.loc[idx].Directory)
            logger.info(f"processing directory: {directory}")
            species_key, ext_pro_key = directory.split("_")[1], directory.split("_")[2]
            payload = create_dataset_model(
                workspace_id=workspace_id,
                metadata=meta,
                species_key=species_key,
                extraction_protocol_key=ext_pro_key)
            dir_path = Path(meta.parent_directory).joinpath(directory)
            file_paths_to_upload: List[str] = []
            for inc_ext in meta.include_extensions:
                files = glob.glob(f"{dir_path.__str__()}/*.{inc_ext}")
                file_paths_to_upload.extend(files)
            for common in meta.common_resources:
                file_paths_to_upload.append(Path(meta.parent_directory).joinpath(common).__str__())
            file_names_to_upload: List[str] = list(map(lambda x: x.split("/")[-1], file_paths_to_upload))
            ok, ds_id, ds_title = client.create_dataset_with(
                payload=payload.model_dump(by_alias=True), logger=logger)
            if not ok:
                logger.info(f"could not process: {directory}")
                continue
            assert ds_id
            assert ds_title
            for file_name, file_path in zip(file_names_to_upload, file_paths_to_upload):
                ok, resp = client.upload_files_from(
                    file_name=file_name, file_path=file_path, to=ds_id, logger=logger)
                if not ok:
                    logger.info(f"could not upload: {file_path}, response: {resp}")
                else:
                    logger.info(f"uploaded file: {file_name} to dataset: {ds_title}")
            record.loc[record["Directory"] == directory, "Dataset_ID"] = ds_id
    except Exception:
        exc_type, exc_val, exc_tb = sys.exc_info()
        tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
        message = f"encountered anomaly, aborting due to:\n{''.join(tb.format())}"
        logger.info(message)
    return record


if __name__ == "__main__":
    meta = Metadata(file="meta/meta.yaml").content
    record: pd.DataFrame = pd.read_excel(DATASET_RECORD, na_filter=False)
    start: float = time.time()
    LOGGER.setLevel(logging.DEBUG)
    handler = logging.FileHandler(Path().absolute().joinpath(LOG_NAME).__str__())
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(name)s: %(message)s")
    handler.setFormatter(fmt)
    LOGGER.addHandler(handler)
    client = RADARClient(uri=RADAR_URI, logger=LOGGER)
    wsp_id: Optional[str] = query_workspace(client=client, name=meta.workspace, logger=LOGGER)
    if wsp_id:
        print(f"Successfully queried workspace: {wsp_id}")
        record = create_dataset(record=record, meta=meta, workspace_id=wsp_id, logger=LOGGER)
    record.to_excel(DATASET_RECORD, index=False)
    LOGGER.removeHandler(handler)
    handler.close()
    end: float = time.time()
    print(f"Elapsed time(Hrs): {(end - start)/3600}")
