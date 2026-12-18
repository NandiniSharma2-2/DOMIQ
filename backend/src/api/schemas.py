from typing import Literal

from pydantic import BaseModel, Field


Classification = Literal["LEGITIMATE_LIKE", "DGA_LIKE"]


class AnalyzeRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=2048)


class DomainCharacteristics(BaseModel):
    hostname_length: int
    alphabetic_characters: int
    numeric_characters: int
    hyphen_count: int
    digit_ratio: float
    character_diversity: int
    tld: str


class AnalyzeResponse(BaseModel):
    submitted_domain: str
    normalized_domain: str
    classification: Classification
    dga_model_score: float
    operating_threshold: float
    explanation: str
    characteristics: DomainCharacteristics
    model_identifier: str


class HealthResponse(BaseModel):
    api_status: str
    model_loading_status: Literal["loaded", "not_loaded", "load_failed"]
    model_name: str
    model_identifier: str
