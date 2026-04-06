from typing import List, Tuple
from sqlalchemy.orm import Session
from app.models.models import Scheme, User


class EligibilityService:
    @staticmethod
    def check_scheme_eligibility(
        scheme_id: int,
        annual_income: float = None,
        state: str = None,
        caste_category: str = None,
        gender: str = None,
        age: int = None,
        db: Session = None
    ) -> Tuple[bool, float, List[str], List[str]]:
        """
        Check eligibility for a scheme
        Returns: (is_eligible, score, matching_reasons, failed_criteria)
        """
        scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
        if not scheme:
            return False, 0, [], ["Scheme not found"]
        
        matching_reasons = []
        failed_criteria = []
        eligibility_score = 0
        max_score = 0
        
        # Check state eligibility
        max_score += 20
        if scheme.eligible_states:
            if state and state.upper() in [s.upper() for s in scheme.eligible_states]:
                eligibility_score += 20
                matching_reasons.append(f"State {state} is eligible")
            else:
                failed_criteria.append(f"State {state} is not in eligible states")
        else:
            eligibility_score += 20
            matching_reasons.append("No state restrictions")
        
        # Check income eligibility
        max_score += 30
        if scheme.min_income is not None and scheme.max_income is not None:
            if annual_income and scheme.min_income <= annual_income <= scheme.max_income:
                eligibility_score += 30
                matching_reasons.append(f"Annual income {annual_income} is within range")
            elif annual_income:
                failed_criteria.append(
                    f"Annual income {annual_income} is outside range "
                    f"({scheme.min_income} - {scheme.max_income})"
                )
        elif scheme.max_income is not None:
            if annual_income and annual_income <= scheme.max_income:
                eligibility_score += 30
                matching_reasons.append(f"Annual income {annual_income} is within limit")
            elif annual_income:
                failed_criteria.append(f"Annual income exceeds {scheme.max_income}")
        else:
            eligibility_score += 30
            matching_reasons.append("No income restrictions")
        
        # Check caste eligibility
        max_score += 20
        if scheme.eligible_castes:
            if caste_category and caste_category.upper() in [c.upper() for c in scheme.eligible_castes]:
                eligibility_score += 20
                matching_reasons.append(f"Caste category {caste_category} is eligible")
            elif caste_category:
                failed_criteria.append(f"Caste category {caste_category} is not eligible")
        else:
            eligibility_score += 20
            matching_reasons.append("No caste restrictions")
        
        # Check gender eligibility
        max_score += 15
        if scheme.eligible_genders:
            if gender and gender.upper() in [g.upper() for g in scheme.eligible_genders]:
                eligibility_score += 15
                matching_reasons.append(f"Gender {gender} is eligible")
            elif gender:
                failed_criteria.append(f"Gender {gender} is not eligible")
        else:
            eligibility_score += 15
            matching_reasons.append("No gender restrictions")
        
        # Check age eligibility
        max_score += 15
        if scheme.min_age is not None and scheme.max_age is not None:
            if age and scheme.min_age <= age <= scheme.max_age:
                eligibility_score += 15
                matching_reasons.append(f"Age {age} is within range")
            elif age:
                failed_criteria.append(f"Age {age} is outside range ({scheme.min_age} - {scheme.max_age})")
        elif scheme.max_age is not None:
            if age and age <= scheme.max_age:
                eligibility_score += 15
                matching_reasons.append(f"Age {age} is within limit")
            elif age:
                failed_criteria.append(f"Age exceeds {scheme.max_age}")
        else:
            eligibility_score += 15
            matching_reasons.append("No age restrictions")
        
        # Calculate percentage score
        score_percentage = (eligibility_score / max_score * 100) if max_score > 0 else 0
        is_eligible = len(failed_criteria) == 0 and score_percentage >= 70
        
        return is_eligible, score_percentage, matching_reasons, failed_criteria
    
    @staticmethod
    def find_matching_schemes(
        annual_income: float,
        state: str,
        caste_category: str = None,
        gender: str = None,
        age: int = None,
        db: Session = None
    ) -> List[dict]:
        """
        Find all matching schemes for a user
        Returns list of schemes with eligibility scores
        """
        schemes = db.query(Scheme).all()
        matching_schemes = []
        
        for scheme in schemes:
            is_eligible, score, reasons, failed = EligibilityService.check_scheme_eligibility(
                scheme_id=scheme.id,
                annual_income=annual_income,
                state=state,
                caste_category=caste_category,
                gender=gender,
                age=age,
                db=db
            )
            
            if score >= 50:  # Include schemes with at least 50% match
                matching_schemes.append({
                    "scheme_id": scheme.id,
                    "name": scheme.name,
                    "code": scheme.code,
                    "eligibility_score": round(score, 2),
                    "is_eligible": is_eligible,
                    "reasons": reasons,
                    "ministry": scheme.ministry,
                    "benefits": scheme.benefits
                })
        
        # Sort by eligibility score
        matching_schemes.sort(key=lambda x: x["eligibility_score"], reverse=True)
        
        return matching_schemes
