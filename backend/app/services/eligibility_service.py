from typing import List, Tuple
from sqlalchemy.orm import Session
from app.models.models import Scheme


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
        Check eligibility for a scheme.
        Returns: (is_eligible, score, matching_reasons, failed_criteria)
        """
        scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
        if not scheme:
            return False, 0, [], ["Scheme not found"]

        matching_reasons = []
        failed_criteria = []
        eligibility_score = 0
        max_score = 0

        # Check state eligibility (treat "All" as nationwide wildcard)
        max_score += 20
        eligible_states_upper = [s.upper() for s in (scheme.eligible_states or [])]
        if eligible_states_upper and "ALL" not in eligible_states_upper:
            if state and state.upper() in eligible_states_upper:
                eligibility_score += 20
                matching_reasons.append(f"State {state} is eligible")
            else:
                state_label = state or "Not provided"
                failed_criteria.append(f"State {state_label} is not in eligible states")
        else:
            eligibility_score += 20
            matching_reasons.append("Available across all Indian states")

        # Check income eligibility (use `is not None` so 0 is evaluated properly)
        max_score += 30
        if scheme.min_income is not None and scheme.max_income is not None:
            if annual_income is not None and scheme.min_income <= annual_income <= scheme.max_income:
                eligibility_score += 30
                matching_reasons.append(f"Annual income ₹{int(annual_income):,} is within range (₹{int(scheme.min_income):,} – ₹{int(scheme.max_income):,})")
            elif annual_income is not None:
                failed_criteria.append(
                    f"Annual income ₹{int(annual_income):,} is outside range "
                    f"(₹{int(scheme.min_income):,} – ₹{int(scheme.max_income):,})"
                )
        elif scheme.max_income is not None:
            if annual_income is not None and annual_income <= scheme.max_income:
                eligibility_score += 30
                matching_reasons.append(f"Annual income ₹{int(annual_income):,} is within limit (≤ ₹{int(scheme.max_income):,})")
            elif annual_income is not None:
                failed_criteria.append(f"Annual income ₹{int(annual_income):,} exceeds limit (₹{int(scheme.max_income):,})")
        elif scheme.min_income is not None:
            if annual_income is not None and annual_income >= scheme.min_income:
                eligibility_score += 30
                matching_reasons.append(f"Annual income ₹{int(annual_income):,} meets minimum (≥ ₹{int(scheme.min_income):,})")
            elif annual_income is not None:
                failed_criteria.append(f"Annual income ₹{int(annual_income):,} is below minimum (₹{int(scheme.min_income):,})")
        else:
            eligibility_score += 30
            matching_reasons.append("No income restrictions")

        # Check caste eligibility
        max_score += 20
        eligible_castes_upper = [c.upper() for c in (scheme.eligible_castes or [])]
        if eligible_castes_upper and "ALL" not in eligible_castes_upper:
            if caste_category and caste_category.upper() in eligible_castes_upper:
                eligibility_score += 20
                matching_reasons.append(f"Category {caste_category} is eligible")
            elif caste_category:
                failed_criteria.append(f"Category {caste_category} is not eligible")
        else:
            eligibility_score += 20
            matching_reasons.append("No caste/category restrictions")

        # Check gender eligibility
        max_score += 15
        eligible_genders_upper = [g.upper() for g in (scheme.eligible_genders or [])]
        if eligible_genders_upper and "ALL" not in eligible_genders_upper:
            if gender and gender.upper() in eligible_genders_upper:
                eligibility_score += 15
                matching_reasons.append(f"Gender {gender} is eligible")
            elif gender:
                failed_criteria.append(f"Gender {gender} is not eligible")
        else:
            eligibility_score += 15
            matching_reasons.append("No gender restrictions")

        # Check age eligibility (use `is not None` so age 0 works for child schemes like SSY)
        max_score += 15
        if scheme.min_age is not None and scheme.max_age is not None:
            if age is not None and scheme.min_age <= age <= scheme.max_age:
                eligibility_score += 15
                matching_reasons.append(f"Age {age} is within range ({scheme.min_age}–{scheme.max_age} yrs)")
            elif age is not None:
                failed_criteria.append(f"Age {age} is outside range ({scheme.min_age}–{scheme.max_age} yrs)")
        elif scheme.min_age is not None:
            if age is not None and age >= scheme.min_age:
                eligibility_score += 15
                matching_reasons.append(f"Age {age} meets minimum ({scheme.min_age}+ yrs)")
            elif age is not None:
                failed_criteria.append(f"Age {age} is below minimum ({scheme.min_age} yrs)")
        elif scheme.max_age is not None:
            if age is not None and age <= scheme.max_age:
                eligibility_score += 15
                matching_reasons.append(f"Age {age} is within limit (≤ {scheme.max_age} yrs)")
            elif age is not None:
                failed_criteria.append(f"Age {age} exceeds maximum ({scheme.max_age} yrs)")
        else:
            eligibility_score += 15
            matching_reasons.append("No age restrictions")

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
        """Find all matching schemes for a user, sorted by eligibility score."""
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

            if score >= 50:
                matching_schemes.append({
                    "scheme_id": scheme.id,
                    "name": scheme.name,
                    "code": scheme.code,
                    "eligibility_score": round(score, 2),
                    "is_eligible": is_eligible,
                    "reasons": reasons,
                    "failed_criteria": failed,
                    "ministry": scheme.ministry,
                    "benefits": scheme.benefits
                })

        matching_schemes.sort(key=lambda x: x["eligibility_score"], reverse=True)
        return matching_schemes
