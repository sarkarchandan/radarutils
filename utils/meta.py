"""
meta.py
-------
Encapsulates parsing metadata utilities.
"""
from pathlib import Path
from typing import Dict, List
from pydantic import BaseModel
import yaml

class Meta(BaseModel):
    """Models the metadata schema"""
    workspace: str
    responsible: str
    creators: List[str]
    title: str
    description: str
    subject_area: str
    additional_subject_area: str
    resource: str
    resource_type: str
    data_source_detail: str
    right: str
    language: str
    production_year: int
    keywords: List[str]
    publishers: List[str]
    data_source: str
    data_processing: List[str]
    softwares: List[str]
    related_information: str
    funding: List[str]
    parent_directory: str
    include_extensions: List[str]
    common_resources: List[str] = []
    specifications: Dict[str, Dict[str, str]]


class Metadata:
    """Encapsulates metadata content"""
    content: Meta
    
    def __init__(self, file: str) -> None:
        meta_file: str = Path().absolute().joinpath(file).__str__()
        with open(file=meta_file, mode="r") as mf:
            self.content = Meta(**yaml.load(mf, Loader=yaml.FullLoader))


if __name__ == "__main__":
    pass