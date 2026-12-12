"""Pydantic request models. Responses are plain dicts so claim payloads keep
the exact field names from the seed/practice JSON files."""

from typing import List, Optional

from pydantic import BaseModel, Field

from config import DOC_REQUIREMENTS

CLAIM_TYPES = list(DOC_REQUIREMENTS.keys())
DOCUMENT_TYPES = sorted({d for docs in DOC_REQUIREMENTS.values() for d in docs})


class LoginIn(BaseModel):
    email: str
    password: str


class ValidateIn(BaseModel):
    policy_no: str
    reg_no: str


class Declarations(BaseModel):
    driver_had_valid_licence: bool = True
    alcohol_involved: bool = False
    commercial_use: bool = False
    cause: str = "collision"


class EstimateLine(BaseModel):
    item: str
    part_type: str
    amount_inr: int = Field(ge=0)


class ClaimIn(BaseModel):
    """Same shape as practice_claims.json entries. claim_id optional:
    the backend generates CL-xxxx when omitted."""
    claim_id: Optional[str] = None
    policy_no: str
    claim_type: str
    incident_date: str
    reported_at: Optional[str] = None
    garage_id: str
    description: Optional[str] = ""
    declarations: Declarations = Field(default_factory=Declarations)
    documents_submitted: List[str] = Field(default_factory=list)
    estimate: List[EstimateLine] = Field(default_factory=list)


class StatusIn(BaseModel):
    status: str
    reason: str = ""
    approved_amount_inr: Optional[int] = None


class NoteIn(BaseModel):
    note: str
    visible_to_customer: bool = False


class DocumentsIn(BaseModel):
    documents: List[str]


class RunSlaIn(BaseModel):
    now: Optional[str] = None
