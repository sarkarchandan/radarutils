"""
model.py
--------
Encapsulates data modelling utilities for RADAR Datasets.
"""
from datetime import datetime
from typing import List, Dict, Optional
from pydantic import BaseModel, Field, computed_field
from utils.meta import Meta, Metadata
###################################################################################################
# Data Models - RADAR Dataset
###################################################################################################
class ORCID(BaseModel):
    schemeURI: str = "http://orcid.org/"
    nameIdentifierScheme: str = "ORCID"  # RADAR KeyWords
    value: str


class Creator(BaseModel):
    creatorName: str
    familyName: str
    givenName: str
    nameIdentifier: List[ORCID]


class Creators(BaseModel):
    creator: List[Creator]


class Description(BaseModel):
    value: str  # Format string
    descriptionType: str = "TECHNICAL_REMARKS"  # RADAR KeyWords


class Descriptions(BaseModel):
    description: List[Description]


class SubjectArea(BaseModel):
    controlledSubjectAreaName: str
    additionalSubjectAreaName: str


class SubjectAreas(BaseModel):
    subjectArea: List[SubjectArea]


class Publisher(BaseModel):
    value: str
    schemeURI: str = "https://ror.org/"
    nameIdentifierScheme: str = "ROR"  # RADAR KeyWords
    ror_id: str = Field(exclude=True)

    @computed_field
    @property
    def nameIdentifier(self) -> str:
        return f"https://ror.org/{self.ror_id}"


class Publishers(BaseModel):
    publisher: List[Publisher]


class KeywordValue(BaseModel):
    value: str


class Keywords(BaseModel):
    keyword: List[KeywordValue]


class RightHolders(BaseModel):
    rightsHolder: List[Publisher]


class DataProcessing(BaseModel):
    dataProcessing: List[str]


class Resource(BaseModel):
    value: str
    resourceType: str


class DataSource(BaseModel):
    value: str
    dataSourceDetail: str


class DataSources(BaseModel):
    dataSource: List[DataSource]


class Software(BaseModel):
    value: str
    softwareVersion: str
2

class SoftwareType(BaseModel):
    type_: str = Field(serialization_alias="type", default="RESOURCE_PROCESSING")  # RADAR Keywords
    softwareName: List[Software]


class SoftwareTypes(BaseModel):
    softwareType: List[SoftwareType]


class RelatedInformation(BaseModel):
    value: str
    relatedInformationType: str = "Domain-specific Metadata"  # Reasonable Default


class RelatedInformations(BaseModel):
    relatedInformation: List[RelatedInformation]


class FundingReference(BaseModel):
    funderName: str
    ror_id: str = Field(exclude=True)
    awardNumber: str

    @computed_field
    @property
    def funderIdentifier(self) ->Dict[str, str]:
        return { "type": "ROR", "value": f"https://ror.org/{self.ror_id}" }  # RADAR KeyWords


class FundingReferences(BaseModel):
    fundingReference: List[FundingReference]


class TechnicalMetadata(BaseModel):
    responsibleEmail: str
    retentionPeriod: int = 25  # Reasonable Default
    publicationBacklink: str = "https://www.ips.kit.edu/5900.php"
    schema_: Dict[str, str] = Field(
        serialization_alias="schema", default={"key": "RDDM", "version": "9.2"})  # RADAR KeyWords


class DescriptiveMetadata(BaseModel):
    creators: Creators
    title: str  # Format string
    descriptions: Descriptions  # Format string
    productionYear: int
    publicationYear: int = datetime.now().year
    keywords: Keywords
    language: str
    subjectAreas: SubjectAreas
    publishers: Publishers
    resource: Resource
    dataSources: DataSources
    right: str = Field(exclude=True)
    rightsHolders: RightHolders
    processing: DataProcessing
    software: SoftwareTypes
    relatedInformations: RelatedInformations
    fundingReferences: FundingReferences

    @computed_field
    @property
    def rights(self) -> Dict[str, str]:
        return { "controlledRights": self.right }


class Dataset(BaseModel):
    parentId: str  # Workspace ID
    hasChildren: bool = True
    technicalMetadata: TechnicalMetadata
    descriptiveMetadata: DescriptiveMetadata


class ModDataset(Dataset):
    dataset_id: str = Field(serialization_alias="id")
###################################################################################################
def create_dataset_model(workspace_id: str, metadata: Meta, **kwargs) -> Dataset:
    creators: List[Creator] = []
    for creator in metadata.creators:
        name, orcid = creator.split("|")[0], creator.split("|")[1]
        fam_name, giv_name = name.split(", ")[0], name.split(", ")[1]
        creators.append(    
            Creator(
                creatorName=name,
                familyName=fam_name,
                givenName=giv_name,
                nameIdentifier=[ORCID(value=orcid)])
        )
    keyword_values: List[KeywordValue] = []
    for kw in metadata.keywords:
        keyword_values.append(KeywordValue(value=kw))
    publishers: List[Publisher] = []
    for pub in metadata.publishers:
        pub_name, pub_ror = pub.split("|")[0], pub.split("|")[1]
        publishers.append(Publisher(value=pub_name, ror_id=pub_ror))
    softwares: List[Software] = []
    for sw in metadata.softwares:
        value, version = sw.split(" - ")[0], sw.split(" - ")[1]
        softwares.append(Software(value=value, softwareVersion=version))
    funding_references: List[FundingReference] = []
    for funding in metadata.funding:
        funder, ror, award = funding.split("|")[0], funding.split("|")[1], funding.split("|")[2]
        funding_references.append(
            FundingReference(funderName=funder, ror_id=ror, awardNumber=award))
    ###########################################################################################
    # Project-specific (subjected to change)
    species = metadata.specifications["species"]
    extraction_protocols = metadata.specifications["extraction_protocols"]
    species_key: Optional[str] = kwargs.get("species_key", None)
    extraction_protocol_key: Optional[str] = kwargs.get("extraction_protocol_key", None)
    assert species_key
    assert extraction_protocol_key
    ###########################################################################################
    return Dataset(
        parentId=workspace_id,
        technicalMetadata=TechnicalMetadata(responsibleEmail=metadata.responsible),
        descriptiveMetadata=DescriptiveMetadata(
            creators=Creators(creator=creators),
            title=metadata.title.format(species[species_key], extraction_protocol_key),
            descriptions=Descriptions(description=[Description(
                value=metadata.description.format(
                    species[species_key],
                    extraction_protocols[extraction_protocol_key]))]),
            productionYear=metadata.production_year,
            keywords=Keywords(keyword=keyword_values),
            language=metadata.language,
            subjectAreas=SubjectAreas(subjectArea=[SubjectArea(
                controlledSubjectAreaName=metadata.subject_area,
                additionalSubjectAreaName=metadata.additional_subject_area)]),
            publishers=Publishers(publisher=publishers),
            resource=Resource(value=metadata.resource, resourceType=metadata.resource_type),
            dataSources=DataSources(dataSource=[DataSource(
                value=metadata.data_source, dataSourceDetail=metadata.data_source_detail)]),
            right=metadata.right,
            rightsHolders=RightHolders(rightsHolder=publishers),
            processing=DataProcessing(dataProcessing=metadata.data_processing),
            software=SoftwareTypes(softwareType=[SoftwareType(softwareName=softwares)]),
            relatedInformations=RelatedInformations(
                relatedInformation=[RelatedInformation(value=metadata.related_information)]),
            fundingReferences=FundingReferences(fundingReference=funding_references)
        )
    )


if __name__ == "__main__":
    metadata = Metadata(file="meta/irradiation.yaml")
    payload = create_dataset_model(
        workspace_id="dummy",
        metadata=metadata.content,
        species_key="granarius",
        extraction_protocol_key="QE")
    print(payload.model_dump_json(by_alias=True))
