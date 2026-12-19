"""
NeuroRecovery Lab - Seed Loader Service (Batch 03)
Ensures the 10 synthetic patient records and authorized papers are seeded
in any active database (PostgreSQL or local dev SQLite).
"""

import json
from datetime import date
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.patient import (
    Patient,
    PatientHistoryEvent,
    SubstanceOrBehaviorUse,
    TriggerAndRiskFactor,
    PreviousIntervention,
    ProgressObservation,
)
from backend.app.models.paper import ResearchPaper
from backend.tests.test_patient_data_model import parse_sql_seed_data

SEEDS_SQL_FILE = Path(__file__).resolve().parent.parent / "database" / "seeds" / "001_seed_synthetic_patients.sql"


def to_date(val):
    """Safely converts string/date to datetime.date."""
    if not val:
        return None
    if isinstance(val, date):
        return val
    try:
        return date.fromisoformat(str(val).strip())
    except Exception:
        return None

# Authorized research papers catalog as specified in docs/SPEC.md
AUTHORIZED_PAPERS_DATA = [
    {
        "id": "WHO-mhGAP-2023",
        "title": "WHO mhGAP Guideline for Mental, Neurological and Substance Use Disorders (2023 Update)",
        "short_title": "WHO mhGAP Guideline (2023)",
        "authors": "World Health Organization",
        "publication_year": 2023,
        "doi": "WHO/MSD/MER/2023.1",
        "publisher": "World Health Organization (Geneva)",
        "summary": "Evidence-based guidelines for non-specialized health settings covering pharmacological and psychosocial interventions for substance use disorders including alcohol, opioid, cannabis, and stimulant dependence.",
        "topics": "Alcohol, Opioids, Cannabis, Stimulants, Psychosocial, Pharmacotherapy",
    },
    {
        "id": "NIDA-Principles-3rd",
        "title": "Principles of Drug Addiction Treatment: A Research-Based Guide (Third Edition)",
        "short_title": "NIDA Principles of Drug Addiction Treatment",
        "authors": "National Institute on Drug Abuse (NIDA)",
        "publication_year": 2018,
        "doi": "NIH Pub. No. 12-4180",
        "publisher": "National Institutes of Health (NIH)",
        "summary": "Thirteen fundamental treatment principles outlining that addiction is a treatable chronic disease requiring comprehensive, individualized care beyond acute medical detoxification.",
        "topics": "Chronic Care, Duration, Behavioral Therapies, Relapse Prevention",
    },
    {
        "id": "Cochrane-AUD-2025",
        "title": "Combined Pharmacological and Psychosocial Interventions for Alcohol Use Disorder",
        "short_title": "Cochrane Systematic Review: Alcohol Use Disorder (2025)",
        "authors": "Cochrane Drugs and Alcohol Group",
        "publication_year": 2025,
        "doi": "10.1002/14651858.CD015673.pub2",
        "publisher": "Cochrane Database of Systematic Reviews",
        "summary": "A 2025 Cochrane review (CD015673) examining combined pharmacological and psychosocial interventions for alcohol use disorder. Consult the retrieved source passages for outcomes and certainty; do not infer a single treatment ranking from the catalog summary.",
        "topics": "Alcohol, Acamprosate, Naltrexone, CBT, Network Meta-Analysis",
    },
]


def ensure_seed_data(db: Session) -> None:
    """Checks if database is populated; if empty, populates all 10 synthetic patients and papers."""
    existing_patient = db.scalars(select(Patient).limit(1)).first()
    if not existing_patient:
        parsed_data = parse_sql_seed_data(SEEDS_SQL_FILE)
        
        # 1. Insert Patients
        for p in parsed_data["patients"]:
            questions = p.get("suggested_research_questions")
            if isinstance(questions, str):
                try:
                    questions = json.loads(questions)
                except Exception:
                    questions = []
            patient_obj = Patient(
                id=p["id"],
                synthetic_name=p["synthetic_name"],
                age=p["age"],
                gender=p["gender"],
                occupation=p["occupation"],
                primary_diagnosis=p["primary_diagnosis"],
                overall_severity=p["overall_severity"],
                readiness_stage=p["readiness_stage"],
                brief_history_summary=p["brief_history_summary"],
                synthetic_background=p["synthetic_background"],
                social_context=p["social_context"],
                living_situation=p["living_situation"],
                family_history_summary=p.get("family_history_summary"),
                legal_or_employment_risk=p.get("legal_or_employment_risk"),
                suggested_research_questions=questions,
                is_synthetic=True,
                synthetic_disclaimer=p.get("synthetic_disclaimer", "SYNTHETIC RECORD"),
            )
            db.add(patient_obj)
        db.flush()

        # 2. Insert Events
        for ev in parsed_data["patient_history_events"]:
            db.add(PatientHistoryEvent(
                patient_id=ev["patient_id"],
                event_date=to_date(ev["event_date"]),
                patient_age_at_event=ev["patient_age_at_event"],
                event_type=ev["event_type"],
                title=ev["title"],
                description=ev["description"],
                severity_level=ev["severity_level"],
                source_of_information=ev["source_of_information"],
                is_synthetic=True,
            ))

        # 3. Insert Substances
        for s in parsed_data["substance_or_behavior_use"]:
            db.add(SubstanceOrBehaviorUse(
                patient_id=s["patient_id"],
                substance_or_behavior_type=s["substance_or_behavior_type"],
                is_primary=bool(s["is_primary"]),
                pattern_of_use=s["pattern_of_use"],
                frequency=s["frequency"],
                route_of_administration=s["route_of_administration"],
                typical_daily_dose_or_duration=s["typical_daily_dose_or_duration"],
                age_of_onset=s["age_of_onset"],
                years_of_regular_use=s["years_of_regular_use"],
                physical_tolerance_reported=bool(s["physical_tolerance_reported"]),
                withdrawal_symptoms_description=s.get("withdrawal_symptoms_description"),
                last_used_date=to_date(s.get("last_used_date")),
                is_synthetic=True,
            ))

        # 4. Insert Triggers
        for t in parsed_data["triggers_and_risk_factors"]:
            db.add(TriggerAndRiskFactor(
                patient_id=t["patient_id"],
                category=t["category"],
                trigger_description=t["trigger_description"],
                impact_level=t["impact_level"],
                is_modifiable=bool(t["is_modifiable"]),
                coping_strategy_attempted=t.get("coping_strategy_attempted"),
                notes=t.get("notes"),
                is_synthetic=True,
            ))

        # 5. Insert Previous Interventions
        for i in parsed_data["previous_interventions"]:
            db.add(PreviousIntervention(
                patient_id=i["patient_id"],
                intervention_type=i["intervention_type"],
                modality_or_medication=i["modality_or_medication"],
                approx_start_date=to_date(i.get("approx_start_date")),
                approx_end_date=to_date(i.get("approx_end_date")),
                duration_weeks=i.get("duration_weeks"),
                completion_status=i["completion_status"],
                reported_outcome=i["reported_outcome"],
                perceived_barriers_or_reasons_for_relapse=i.get("perceived_barriers_or_reasons_for_relapse"),
                is_synthetic=True,
            ))

        # 6. Insert Progress Observations
        for o in parsed_data["progress_observations"]:
            vitals = o.get("vital_signs")
            if isinstance(vitals, str):
                try: vitals = json.loads(vitals)
                except Exception: vitals = None
            biomarkers = o.get("biomarkers_or_lab_findings")
            if isinstance(biomarkers, str):
                try: biomarkers = json.loads(biomarkers)
                except Exception: biomarkers = None

            db.add(ProgressObservation(
                patient_id=o["patient_id"],
                observation_date=to_date(o["observation_date"]),
                readiness_stage=o["readiness_stage"],
                observed_behavioral_signs=o["observed_behavioral_signs"],
                mental_status_exam_summary=o["mental_status_exam_summary"],
                physical_exam_findings=o["physical_exam_findings"],
                vital_signs=vitals,
                biomarkers_or_lab_findings=biomarkers,
                current_progress_notes=o["current_progress_notes"],
                immediate_goals=o["immediate_goals"],
                pedagogical_discussion_points=o["pedagogical_discussion_points"],
                is_synthetic=True,
            ))

        db.commit()

    # Ensure Research Papers
    existing_paper = db.scalars(select(ResearchPaper).limit(1)).first()
    if not existing_paper:
        for p in AUTHORIZED_PAPERS_DATA:
            db.add(ResearchPaper(**p))
        db.commit()
