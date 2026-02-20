from dataclasses import dataclass, make_dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Iterator, List,  Optional, Tuple
import numpy as np
import pandas as pd
from tqdm import tqdm

def process_spreadsheet_columns(col: str, replacement: str = "_") -> str:
    """Constructs valid attribute name from spreadsheet column names

    :param col: spreadsheet column name
    :type col: str
    :param replacement: replacement for invalid characters, defaults to "_"
    :type replacement: str, optional
    :return: metadata attribute name
    :rtype: str
    """
    special_chars: List[str] = ["/", " ", "..."]
    for char in special_chars:
        if char in col:
            col = col.replace(char, replacement)
    return col

@dataclass
class MetadataClass:
    """
    Defines a class to describe metadata for ant specimens. This is an
    empty utility class to aid the metadata creation.
    """

class AntScanData:
    """Defines an iterator over AntScan master data"""

    _metadata: pd.DataFrame
    _key: str
    _idx: int
    # Exclusion list is defined as per the legacy metadata spreadsheet. This
    # needs to be updated when the new metadata spreadsheet is available.
    _exclusions: List[str] = [
        "index",
        "LSDF_parent_folder",
        "vial_label",
        "doi"
    ]

    def __init__(self,
                 metadata: str,
                 key: str = "vial_label",
                 sheet: str = "antscan_metadata") -> None:
        self._idx = 0
        self._key = key
        self._metadata = pd.read_excel(metadata, sheet_name=sheet, na_filter=True) 
        self._metadata = self._metadata[~self._metadata["LSDF_parent_folder"].isin(
            [np.nan, np.NaN, np.NAN])]
        self._metadata = self._metadata.fillna("not_available")
        self._metadata = self._metadata.reset_index()

    @property
    def length(self) -> int:
        return len(self._metadata)

    def validate(self, out: str) -> None:
        report: Dict[str, List[str]] = {
            "Specimen": [],
            "Directory": [],
            "File_Stub": [],
            "Num_Files": [],
            "Files": [],
        }
        empty_datasets = 0
        for idx in tqdm(range(self.length), total=self.length):
            files_dir = self._metadata.loc[idx, ["LSDF_parent_folder"]].item()
            files_stub = self._metadata.loc[idx, [self._key]].item()
            specimen = self._metadata.loc[idx, ["taxon_code"]].item()
            files: List[str] = glob.glob(
                    Path(files_dir).joinpath(files_stub).__str__() + ".tif")
            if len(files) == 0:
                empty_datasets += 1
            file_names: List[str] = list(
                    map(lambda file: file.split("/")[-1], files))
            report["Directory"].append(files_dir)
            report["File_Stub"].append(files_stub)
            report["Specimen"].append(specimen)
            report["Num_Files"].append(str(len(files)))
            report["Files"].append(", ".join(file_names))
        if empty_datasets > 0:
            print(f"Found {empty_datasets} empty dataset(s) !!!")
        report_df: pd.DataFrame = pd.DataFrame.from_dict(report)
        report_df.to_excel(out, index=False)

    def get_upload_size_gb(self, length: Optional[int] = None,
                           alt_metadata: Optional[str] = None) -> float:
        if not alt_metadata:
            _alt_metadata = self._metadata
        else:
            _alt_metadata = pd.read_excel(alt_metadata, sheet_name="antscan_metadata",
                                          na_filter=True) 
            _alt_metadata = _alt_metadata[~_alt_metadata["LSDF_parent_folder"].isin(
                [np.nan, np.NaN, np.NAN])]
            _alt_metadata = _alt_metadata.fillna("not_available")
            _alt_metadata = _alt_metadata.reset_index()
        _alt_metadata = _alt_metadata[["LSDF_parent_folder", "vial_label"]]
        if length:
            _alt_metadata = _alt_metadata.iloc[:length, :]
        size_in_gb = 0.
        print(f"Specimens: {len(_alt_metadata)}")
        for directory, file_stub in _alt_metadata.to_numpy():
            path = f"{directory}{file_stub}.tif"
            file_size = os.path.getsize(path) / (1024 * 1024 * 1024)
            print(f"File: {path}, Size(GB): {file_size}")
            size_in_gb += file_size
        return size_in_gb

    def _if_specimen_exists(self, specimen: str) -> Optional[str]:
        """NOTE: This method is inefficient but we needed to do it because
        of a stupid mistake we did with specimen code during creating the
        upload record. There are some specimen codes which include '-' in
        the string but we truncated the string and only took the left hand
        side before the '-'."""
        for spc in self._metadata["specimen_code"].values:
            if specimen in spc:
                return spc
        return None

    def __getitem__(self, specimen: str) -> Dict[str, Any]:
        spc: Optional[str] = self._if_specimen_exists(specimen)
        if spc is not None:
            md: pd.DataFrame = self._metadata.query(f"{'specimen_code'} == '{spc}'")
            md = md.loc[:, ~md.columns.isin(self._exclusions)]
            attributes: List[Tuple[str, object]] = list(
                map(lambda col: (process_spreadsheet_columns(col), str), md.columns)
            )
            mdc = MetadataClass()
            mdc.__class__ = make_dataclass(
                    MetadataClass.__name__, fields=attributes, bases=(MetadataClass, ))
            [setattr(mdc, process_spreadsheet_columns(col), md[col].item()) for col in md.columns]
            return asdict(mdc)
        else:
            raise KeyError(f"Specimen '{specimen}' not found in metadata.")
        
    def __next__(self) -> Tuple[Path, str, Dict[str, Any]]:
        if self._idx >= self.length:
            raise StopIteration
        sdf: pd.DataFrame = self._metadata.iloc[[self._idx]]
        files_dir = Path(sdf.LSDF_parent_folder.item())
        files_stub = sdf[self._key].item()
        sdf = sdf.loc[:, ~sdf.columns.isin(self._exclusions)]
        attributes: List[Tuple[str, object]] = list(
            map(lambda col: (process_spreadsheet_columns(col), str), sdf.columns)
        )
        mdc = MetadataClass()
        mdc.__class__ = make_dataclass(
                MetadataClass.__name__, fields=attributes, bases=(MetadataClass, ))
        [setattr(mdc,
                 process_spreadsheet_columns(col),
                 sdf[col].item()) for col in sdf.columns]
        self._idx += 1
        return files_dir, files_stub, asdict(mdc)

    def __iter__(self) -> Iterator:
        return self


if __name__ == "__main__":
    pass