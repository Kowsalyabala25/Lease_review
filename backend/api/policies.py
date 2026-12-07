import json
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import PolicyRule, ProhibitedTerm
from schemas.policy_schemas import (
    PolicyRuleResponse, PolicyRuleUpdate,
    ProhibitedTermResponse, ProhibitedTermCreate, ProhibitedTermUpdate,
    CompanyStandardsResponse
)
from config import settings

router = APIRouter(prefix="/policies", tags=["Company Policies"])

def init_default_policies_if_empty(db: Session):
    if db.query(PolicyRule).count() == 0:
        if settings.POLICIES_FILE.exists():
            with open(settings.POLICIES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for r in data.get("rules", []):
                    rule = PolicyRule(
                        id=r["id"],
                        category=r["category"],
                        name=r["name"],
                        description=r["description"],
                        min_months=r.get("min_months"),
                        max_months=r.get("max_months"),
                        min_days=r.get("min_days"),
                        max_days=r.get("max_days"),
                        max_return_days=r.get("max_return_days"),
                        min_cure_days=r.get("min_cure_days"),
                        severity_if_violated=r.get("severity_if_violated", "HIGH"),
                        required=r.get("required", True),
                        prohibited_conditions=r.get("prohibited_conditions", []),
                        standard_position_text=r["standard_position_text"],
                        is_active=True
                    )
                    db.add(rule)
                for p in data.get("prohibited_terms", []):
                    p_term = ProhibitedTerm(
                        id=p["id"],
                        term=p["term"],
                        description=p["description"],
                        severity=p.get("severity", "CRITICAL"),
                        is_active=True
                    )
                    db.add(p_term)
                db.commit()

@router.get("", response_model=CompanyStandardsResponse)
def get_company_standards(db: Session = Depends(get_db)):
    init_default_policies_if_empty(db)
    rules = db.query(PolicyRule).all()
    prohibited_terms = db.query(ProhibitedTerm).all()
    return {
        "rules": rules,
        "prohibited_terms": prohibited_terms,
        "version": "1.0"
    }

@router.put("/rules/{rule_id}", response_model=PolicyRuleResponse)
def update_policy_rule(rule_id: str, update_data: PolicyRuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(PolicyRule).filter(PolicyRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail=f"Policy rule '{rule_id}' not found")
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for k, v in update_dict.items():
        setattr(rule, k, v)
    
    db.commit()
    db.refresh(rule)
    return rule

@router.post("/prohibited-terms", response_model=ProhibitedTermResponse)
def create_prohibited_term(payload: ProhibitedTermCreate, db: Session = Depends(get_db)):
    term_id = f"PROHIBITED_{uuid.uuid4().hex[:8].upper()}"
    p_term = ProhibitedTerm(
        id=term_id,
        term=payload.term,
        description=payload.description,
        severity=payload.severity,
        is_active=True
    )
    db.add(p_term)
    db.commit()
    db.refresh(p_term)
    return p_term

@router.put("/prohibited-terms/{term_id}", response_model=ProhibitedTermResponse)
def update_prohibited_term(term_id: str, update_data: ProhibitedTermUpdate, db: Session = Depends(get_db)):
    term = db.query(ProhibitedTerm).filter(ProhibitedTerm.id == term_id).first()
    if not term:
        raise HTTPException(status_code=404, detail=f"Prohibited term '{term_id}' not found")
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for k, v in update_dict.items():
        setattr(term, k, v)
    
    db.commit()
    db.refresh(term)
    return term

@router.delete("/prohibited-terms/{term_id}")
def delete_prohibited_term(term_id: str, db: Session = Depends(get_db)):
    term = db.query(ProhibitedTerm).filter(ProhibitedTerm.id == term_id).first()
    if not term:
        raise HTTPException(status_code=404, detail="Prohibited term not found")
    db.delete(term)
    db.commit()
    return {"message": f"Prohibited term '{term.term}' deleted successfully"}
