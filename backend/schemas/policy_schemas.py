from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class PolicyRuleBase(BaseModel):
    id: str
    category: str
    name: str
    description: str
    min_months: Optional[float] = None
    max_months: Optional[float] = None
    min_days: Optional[int] = None
    max_days: Optional[int] = None
    max_return_days: Optional[int] = None
    min_cure_days: Optional[int] = None
    severity_if_violated: str = "HIGH"
    required: bool = True
    prohibited_conditions: List[str] = Field(default_factory=list)
    standard_position_text: str
    is_active: bool = True

class PolicyRuleUpdate(BaseModel):
    category: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    min_months: Optional[float] = None
    max_months: Optional[float] = None
    min_days: Optional[int] = None
    max_days: Optional[int] = None
    max_return_days: Optional[int] = None
    min_cure_days: Optional[int] = None
    severity_if_violated: Optional[str] = None
    required: Optional[bool] = None
    prohibited_conditions: Optional[List[str]] = None
    standard_position_text: Optional[str] = None
    is_active: Optional[bool] = None

class PolicyRuleResponse(PolicyRuleBase):
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True

class ProhibitedTermBase(BaseModel):
    id: str
    term: str
    description: str
    severity: str = "CRITICAL"
    is_active: bool = True

class ProhibitedTermUpdate(BaseModel):
    term: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    is_active: Optional[bool] = None

class ProhibitedTermResponse(ProhibitedTermBase):
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True

class CompanyStandardsResponse(BaseModel):
    rules: List[PolicyRuleResponse]
    prohibited_terms: List[ProhibitedTermResponse]
    version: str = "1.0"
