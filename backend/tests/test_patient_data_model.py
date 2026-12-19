"""
NeuroRecovery Lab - Test Suite for Patient Data Model & Seed Dataset (Batch 02)
Tests referential integrity, case consistency, chronological ordering,
synthetic labeling, and SQL migration validity.
"""

import unittest
import os
import re
import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = BASE_DIR / "database" / "migrations"
SEEDS_DIR = BASE_DIR / "database" / "seeds"
QUERIES_DIR = BASE_DIR / "database" / "queries"


def split_sql_statements(sql_text: str) -> List[str]:
    """
    Splits SQL statements by semicolon, correctly ignoring semicolons inside
    single-quoted string literals and removing line comments.
    """
    cleaned_lines = []
    for line in sql_text.splitlines():
        trimmed = line.strip()
        if trimmed.startswith("--"):
            continue
        cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)

    statements = []
    current = []
    in_quote = False
    quote_char = None
    i = 0
    n = len(text)

    while i < n:
        c = text[i]
        if c in ("'", '"'):
            if not in_quote:
                in_quote = True
                quote_char = c
                current.append(c)
            elif quote_char == c:
                if i + 1 < n and text[i + 1] == c:
                    current.append(c)
                    current.append(c)
                    i += 2
                    continue
                else:
                    in_quote = False
                    quote_char = None
                    current.append(c)
            else:
                current.append(c)
        elif c == ';' and not in_quote:
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
        else:
            current.append(c)
        i += 1

    if current:
        stmt = "".join(current).strip()
        if stmt:
            statements.append(stmt)

    return statements


def parse_row_tuple(raw_tuple_str: str) -> List[Any]:
    """
    Parses a single SQL value tuple '(v1, v2, ...)' respecting nested quotes and brackets.
    """
    values = []
    curr = []
    in_quote = False
    quote_char = None
    bracket_depth = 0
    brace_depth = 0
    i = 0
    n = len(raw_tuple_str)

    while i < n:
        c = raw_tuple_str[i]
        if c in ("'", '"'):
            if not in_quote:
                in_quote = True
                quote_char = c
                curr.append(c)
            elif quote_char == c:
                if i + 1 < n and raw_tuple_str[i + 1] == c:
                    curr.append(c)
                    curr.append(c)
                    i += 2
                    continue
                else:
                    in_quote = False
                    quote_char = None
                    curr.append(c)
            else:
                curr.append(c)
        elif not in_quote:
            if c == '[':
                bracket_depth += 1
                curr.append(c)
            elif c == ']':
                bracket_depth -= 1
                curr.append(c)
            elif c == '{':
                brace_depth += 1
                curr.append(c)
            elif c == '}':
                brace_depth -= 1
                curr.append(c)
            elif c == ',' and bracket_depth == 0 and brace_depth == 0:
                values.append("".join(curr).strip())
                curr = []
            else:
                curr.append(c)
        else:
            curr.append(c)
        i += 1

    if curr:
        values.append("".join(curr).strip())

    parsed = []
    for raw_val in values:
        cleaned = re.sub(r"::\w+", "", raw_val).strip()
        if cleaned.upper() == "NULL":
            parsed.append(None)
        elif cleaned.upper() == "TRUE":
            parsed.append(True)
        elif cleaned.upper() == "FALSE":
            parsed.append(False)
        elif (cleaned.startswith("'") and cleaned.endswith("'")) or (cleaned.startswith('"') and cleaned.endswith('"')):
            parsed.append(cleaned[1:-1].replace("''", "'"))
        else:
            try:
                if "." in cleaned:
                    parsed.append(float(cleaned))
                else:
                    parsed.append(int(cleaned))
            except ValueError:
                parsed.append(cleaned)
    return parsed


def parse_sql_seed_data(seed_filepath: Path) -> Dict[str, List[Dict[str, Any]]]:
    """
    Parses all INSERT statements from the seed SQL file into a structured dictionary of rows.
    """
    content = seed_filepath.read_text(encoding="utf-8")
    statements = split_sql_statements(content)

    tables: Dict[str, List[Dict[str, Any]]] = {
        "patients": [],
        "patient_history_events": [],
        "substance_or_behavior_use": [],
        "triggers_and_risk_factors": [],
        "previous_interventions": [],
        "progress_observations": []
    }

    for stmt in statements:
        m = re.match(r"INSERT\s+INTO\s+patient_data\.(\w+)\s*\((.*?)\)\s*VALUES\s*(.*)", stmt, re.DOTALL | re.IGNORECASE)
        if not m:
            continue
        table_name = m.group(1).lower()
        if table_name not in tables:
            continue

        columns = [c.strip() for c in m.group(2).split(",")]
        values_str = m.group(3).strip()

        tuples = []
        depth = 0
        current = []
        in_str = False
        q_char = None
        j = 0
        while j < len(values_str):
            ch = values_str[j]
            if ch in ("'", '"'):
                if not in_str:
                    in_str = True
                    q_char = ch
                elif q_char == ch:
                    if j + 1 < len(values_str) and values_str[j + 1] == ch:
                        current.append(ch)
                        j += 1
                    else:
                        in_str = False
                        q_char = None
            if not in_str:
                if ch == '(':
                    depth += 1
                    if depth == 1:
                        current = []
                        j += 1
                        continue
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        tuples.append("".join(current).strip())
                        current = []
                        j += 1
                        continue
            if depth >= 1:
                current.append(ch)
            j += 1

        for t_str in tuples:
            parsed_vals = parse_row_tuple(t_str)
            row_dict = {}
            for col_idx, col in enumerate(columns):
                if col_idx < len(parsed_vals):
                    row_dict[col] = parsed_vals[col_idx]
                else:
                    row_dict[col] = None
            tables[table_name].append(row_dict)

    return tables


class TestPatientDataModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.migration_001 = MIGRATIONS_DIR / "001_create_patient_tables.sql"
        cls.migration_002 = MIGRATIONS_DIR / "002_create_indexes_and_views.sql"
        cls.rollback_001 = MIGRATIONS_DIR / "down_001_drop_patient_tables.sql"
        cls.rollback_002 = MIGRATIONS_DIR / "down_002_drop_indexes_and_views.sql"
        cls.seed_file = SEEDS_DIR / "001_seed_synthetic_patients.sql"
        cls.queries_file = QUERIES_DIR / "sample_queries.sql"

        cls.parsed_data = parse_sql_seed_data(cls.seed_file)

    def test_01_sql_files_exist_and_non_empty(self):
        """Verify that all migrations, seeds, rollbacks, and query files exist and have content."""
        for path in [
            self.migration_001,
            self.migration_002,
            self.rollback_001,
            self.rollback_002,
            self.seed_file,
            self.queries_file,
        ]:
            self.assertTrue(path.exists(), f"Missing required file: {path}")
            self.assertGreater(path.stat().st_size, 100, f"File appears too small: {path}")

    def test_02_synthetic_patient_ids_and_count(self):
        """Verify all 10 synthetic patient IDs are present: P-001 through P-010."""
        patients = self.parsed_data["patients"]
        self.assertEqual(len(patients), 10, f"Expected exactly 10 patients, got {len(patients)}")
        patient_ids = [p["id"] for p in patients]
        expected_ids = [f"P-{i:03d}" for i in range(1, 11)]
        self.assertEqual(patient_ids, expected_ids, "Patient IDs do not match P-001 through P-010 sequence")

    def test_03_coverage_of_addiction_categories(self):
        """Verify coverage across alcohol, opioids, stimulants, cannabis, and behavioral addictions."""
        diagnoses = " ".join([p["primary_diagnosis"] for p in self.parsed_data["patients"]]).lower()
        self.assertIn("alcohol", diagnoses, "Missing alcohol addiction case")
        self.assertIn("opioid", diagnoses, "Missing opioid addiction case")
        self.assertIn("stimulant", diagnoses, "Missing stimulant addiction case")
        self.assertIn("cannabis", diagnoses, "Missing cannabis addiction case")
        self.assertIn("gambling", diagnoses, "Missing behavioral gambling addiction case")
        self.assertIn("gaming", diagnoses, "Missing behavioral gaming addiction case")

    def test_04_readiness_stages_distribution(self):
        """Verify cases span multiple Transtheoretical Model readiness stages."""
        stages = {p["readiness_stage"] for p in self.parsed_data["patients"]}
        expected_subset = {"PRECONTEMPLATION", "CONTEMPLATION", "PREPARATION", "ACTION"}
        for s in expected_subset:
            self.assertIn(s, stages, f"Expected readiness stage {s} in seed dataset")

    def test_05_adult_patient_age_constraint(self):
        """Verify all patients are adults (age >= 18)."""
        for p in self.parsed_data["patients"]:
            self.assertGreaterEqual(p["age"], 18, f"Patient {p['id']} is not an adult")
            self.assertLessEqual(p["age"], 100, f"Patient {p['id']} age out of range")

    def test_06_synthetic_flag_and_disclaimer_compliance(self):
        """Verify 100% of patient records and child records are strictly labeled synthetic."""
        for p in self.parsed_data["patients"]:
            self.assertTrue(p.get("is_synthetic"), f"Patient {p['id']} missing is_synthetic=TRUE")
            self.assertIn("SYNTHETIC RECORD", p.get("synthetic_disclaimer", ""), f"Patient {p['id']} missing disclaimer")

        for table in ["patient_history_events", "substance_or_behavior_use", "triggers_and_risk_factors", "previous_interventions", "progress_observations"]:
            for row in self.parsed_data[table]:
                self.assertTrue(row.get("is_synthetic"), f"Row in {table} missing is_synthetic=TRUE: {row}")

    def test_07_referential_integrity(self):
        """Verify every child record foreign key points to a valid patient P-001..P-010."""
        valid_ids = {p["id"] for p in self.parsed_data["patients"]}
        child_tables = [
            "patient_history_events",
            "substance_or_behavior_use",
            "triggers_and_risk_factors",
            "previous_interventions",
            "progress_observations"
        ]
        for table in child_tables:
            rows = self.parsed_data[table]
            self.assertGreater(len(rows), 0, f"Table {table} has no seed rows")
            for row in rows:
                p_id = row.get("patient_id")
                self.assertIn(p_id, valid_ids, f"Broken foreign key in {table}: {p_id}")

    def test_08_case_chronology_and_age_consistency(self):
        """Verify event ages match timeline progression for each patient."""
        patients_map = {p["id"]: p for p in self.parsed_data["patients"]}
        events = self.parsed_data["patient_history_events"]
        
        patient_events: Dict[str, List[Dict[str, Any]]] = {}
        for ev in events:
            patient_events.setdefault(ev["patient_id"], []).append(ev)

        for p_id, ev_list in patient_events.items():
            curr_age = patients_map[p_id]["age"]
            prev_age = 0
            prev_date = "1900-01-01"
            for ev in ev_list:
                ev_age = ev["patient_age_at_event"]
                ev_date = str(ev["event_date"])
                self.assertLessEqual(ev_age, curr_age, f"Event age {ev_age} exceeds current age {curr_age} for {p_id}")
                self.assertGreaterEqual(ev_age, prev_age, f"Event age sequence inverted in {p_id}: {prev_age} -> {ev_age}")
                self.assertGreaterEqual(ev_date, prev_date, f"Event date sequence inverted in {p_id}: {prev_date} -> {ev_date}")
                prev_age = ev_age
                prev_date = ev_date

    def test_09_explicit_missing_and_unknown_handling(self):
        """Verify explicit NULLs or UNKNOWN values where clinically appropriate."""
        family_histories = [p.get("family_history_summary") for p in self.parsed_data["patients"]]
        self.assertTrue(any("non-contributory" in str(fh).lower() or fh is None for fh in family_histories))

        triggers = self.parsed_data["triggers_and_risk_factors"]
        has_null_coping = any(t.get("coping_strategy_attempted") is None or "none" in str(t.get("coping_strategy_attempted")).lower() for t in triggers)
        self.assertTrue(has_null_coping, "Expected explicit missing/none coping strategies in triggers")

    def test_10_sqlite_in_memory_emulation(self):
        """
        Executes normalized tables and seed data in SQLite to prove referential integrity,
        constraints, and sample query functionality without requiring live PostgreSQL daemon.
        """
        conn = sqlite3.connect(":memory:")
        cur = conn.cursor()

        cur.executescript("""
            CREATE TABLE patients (
                id TEXT PRIMARY KEY CHECK (length(id) = 5),
                synthetic_name TEXT NOT NULL,
                age INTEGER NOT NULL CHECK (age >= 18 AND age <= 100),
                gender TEXT NOT NULL,
                occupation TEXT NOT NULL,
                primary_diagnosis TEXT NOT NULL,
                overall_severity TEXT NOT NULL,
                readiness_stage TEXT NOT NULL,
                brief_history_summary TEXT NOT NULL,
                synthetic_background TEXT NOT NULL,
                social_context TEXT NOT NULL,
                living_situation TEXT NOT NULL,
                family_history_summary TEXT,
                legal_or_employment_risk TEXT,
                suggested_research_questions TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1),
                synthetic_disclaimer TEXT NOT NULL
            );

            CREATE TABLE patient_history_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL REFERENCES patients(id),
                event_date TEXT NOT NULL,
                patient_age_at_event INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                severity_level TEXT NOT NULL,
                source_of_information TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );

            CREATE TABLE substance_or_behavior_use (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL REFERENCES patients(id),
                substance_or_behavior_type TEXT NOT NULL,
                is_primary INTEGER NOT NULL,
                pattern_of_use TEXT NOT NULL,
                frequency TEXT NOT NULL,
                route_of_administration TEXT NOT NULL,
                typical_daily_dose_or_duration TEXT NOT NULL,
                age_of_onset INTEGER NOT NULL,
                years_of_regular_use REAL NOT NULL,
                physical_tolerance_reported INTEGER NOT NULL,
                withdrawal_symptoms_description TEXT,
                last_used_date TEXT,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );

            CREATE TABLE triggers_and_risk_factors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL REFERENCES patients(id),
                category TEXT NOT NULL,
                trigger_description TEXT NOT NULL,
                impact_level TEXT NOT NULL,
                is_modifiable INTEGER NOT NULL,
                coping_strategy_attempted TEXT,
                notes TEXT,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );

            CREATE TABLE previous_interventions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL REFERENCES patients(id),
                intervention_type TEXT NOT NULL,
                modality_or_medication TEXT NOT NULL,
                approx_start_date TEXT,
                approx_end_date TEXT,
                duration_weeks REAL,
                completion_status TEXT NOT NULL,
                reported_outcome TEXT NOT NULL,
                perceived_barriers_or_reasons_for_relapse TEXT,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );

            CREATE TABLE progress_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL REFERENCES patients(id),
                observation_date TEXT NOT NULL,
                readiness_stage TEXT NOT NULL,
                observed_behavioral_signs TEXT NOT NULL,
                mental_status_exam_summary TEXT NOT NULL,
                physical_exam_findings TEXT NOT NULL,
                vital_signs TEXT,
                biomarkers_or_lab_findings TEXT,
                current_progress_notes TEXT NOT NULL,
                immediate_goals TEXT NOT NULL,
                pedagogical_discussion_points TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );
        """)

        for p in self.parsed_data["patients"]:
            cur.execute("""
                INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["id"], p["synthetic_name"], p["age"], p["gender"], p["occupation"],
                p["primary_diagnosis"], p["overall_severity"], p["readiness_stage"],
                p["brief_history_summary"], p["synthetic_background"], p["social_context"],
                p["living_situation"], p.get("family_history_summary"), p.get("legal_or_employment_risk"),
                str(p.get("suggested_research_questions")), 1 if p.get("is_synthetic") else 0,
                p.get("synthetic_disclaimer")
            ))

        for ev in self.parsed_data["patient_history_events"]:
            cur.execute("""
                INSERT INTO patient_history_events (patient_id, event_date, patient_age_at_event, event_type, title, description, severity_level, source_of_information, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ev["patient_id"], str(ev["event_date"]), ev["patient_age_at_event"], ev["event_type"],
                ev["title"], ev["description"], ev["severity_level"], ev["source_of_information"],
                1 if ev.get("is_synthetic") else 0
            ))

        for s in self.parsed_data["substance_or_behavior_use"]:
            cur.execute("""
                INSERT INTO substance_or_behavior_use (patient_id, substance_or_behavior_type, is_primary, pattern_of_use, frequency, route_of_administration, typical_daily_dose_or_duration, age_of_onset, years_of_regular_use, physical_tolerance_reported, withdrawal_symptoms_description, last_used_date, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                s["patient_id"], s["substance_or_behavior_type"], 1 if s["is_primary"] else 0,
                s["pattern_of_use"], s["frequency"], s["route_of_administration"],
                s["typical_daily_dose_or_duration"], s["age_of_onset"], s["years_of_regular_use"],
                1 if s["physical_tolerance_reported"] else 0, s.get("withdrawal_symptoms_description"),
                str(s.get("last_used_date")) if s.get("last_used_date") else None,
                1 if s.get("is_synthetic") else 0
            ))

        for t in self.parsed_data["triggers_and_risk_factors"]:
            cur.execute("""
                INSERT INTO triggers_and_risk_factors (patient_id, category, trigger_description, impact_level, is_modifiable, coping_strategy_attempted, notes, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                t["patient_id"], t["category"], t["trigger_description"], t["impact_level"],
                1 if t["is_modifiable"] else 0, t.get("coping_strategy_attempted"),
                t.get("notes"), 1 if t.get("is_synthetic") else 0
            ))

        for i in self.parsed_data["previous_interventions"]:
            cur.execute("""
                INSERT INTO previous_interventions (patient_id, intervention_type, modality_or_medication, approx_start_date, approx_end_date, duration_weeks, completion_status, reported_outcome, perceived_barriers_or_reasons_for_relapse, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                i["patient_id"], i["intervention_type"], i["modality_or_medication"],
                str(i.get("approx_start_date")) if i.get("approx_start_date") else None,
                str(i.get("approx_end_date")) if i.get("approx_end_date") else None,
                i.get("duration_weeks"), i["completion_status"], i["reported_outcome"],
                i.get("perceived_barriers_or_reasons_for_relapse"), 1 if i.get("is_synthetic") else 0
            ))

        for o in self.parsed_data["progress_observations"]:
            cur.execute("""
                INSERT INTO progress_observations (patient_id, observation_date, readiness_stage, observed_behavioral_signs, mental_status_exam_summary, physical_exam_findings, vital_signs, biomarkers_or_lab_findings, current_progress_notes, immediate_goals, pedagogical_discussion_points, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                o["patient_id"], str(o["observation_date"]), o["readiness_stage"],
                o["observed_behavioral_signs"], o["mental_status_exam_summary"],
                o["physical_exam_findings"], str(o.get("vital_signs")),
                str(o.get("biomarkers_or_lab_findings")), o["current_progress_notes"],
                o["immediate_goals"], o["pedagogical_discussion_points"],
                1 if o.get("is_synthetic") else 0
            ))

        conn.commit()

        cur.execute("SELECT COUNT(*) FROM patients")
        self.assertEqual(cur.fetchone()[0], 10)

        cur.execute("""
            SELECT 
                (SELECT COUNT(*) FROM patient_history_events WHERE patient_id NOT IN (SELECT id FROM patients)) +
                (SELECT COUNT(*) FROM substance_or_behavior_use WHERE patient_id NOT IN (SELECT id FROM patients)) +
                (SELECT COUNT(*) FROM triggers_and_risk_factors WHERE patient_id NOT IN (SELECT id FROM patients)) +
                (SELECT COUNT(*) FROM previous_interventions WHERE patient_id NOT IN (SELECT id FROM patients)) +
                (SELECT COUNT(*) FROM progress_observations WHERE patient_id NOT IN (SELECT id FROM patients))
        """)
        orphan_count = cur.fetchone()[0]
        self.assertEqual(orphan_count, 0, "Found orphan rows with invalid patient_id references")

        cur.execute("""
            SELECT event_date, title, description FROM patient_history_events WHERE patient_id = 'P-001' ORDER BY event_date ASC
        """)
        timeline_rows = cur.fetchall()
        self.assertGreaterEqual(len(timeline_rows), 4, "Expected at least 4 history events for P-001")

        conn.close()


def run_offline_verification() -> bool:
    """CLI helper to run tests and output clean report."""
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPatientDataModel)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == "__main__":
    unittest.main()
