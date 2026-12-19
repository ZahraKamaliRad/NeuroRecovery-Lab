"""
NeuroRecovery Lab - API Test Suite (Batch 03)
Tests all endpoints, schemas, pagination, business logic, error handling,
and OpenAPI documentation completeness.
"""

import unittest
from fastapi import HTTPException
from backend.app.main import app
from backend.app.database import engine, Base, SessionLocal
from backend.app.seed_loader import ensure_seed_data
from backend.app.routers.health import get_health
from backend.app.routers.patients import list_patients, get_patient, get_history
from backend.app.routers.papers import get_papers
from backend.app.routers.sessions import (
    get_sessions,
    create_new_session,
    get_messages,
    post_message,
)
from backend.app.schemas.session import SessionCreate, MessageCreate
from backend.app.models.user import User


class TestNeuroRecoveryAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            ensure_seed_data(db)
            # Ensure a test student user exists
            test_user = db.query(User).filter(User.google_sub == "test-google-sub-student-1").first()
            if not test_user:
                test_user = User(
                    id="user-test-uuid-001",
                    google_sub="test-google-sub-student-1",
                    email="student1@university.edu",
                    display_name="Student Researcher One",
                    role="student"
                )
                db.add(test_user)
                db.commit()

    def setUp(self):
        self.db = SessionLocal()
        self.test_user = self.db.query(User).filter(User.google_sub == "test-google-sub-student-1").first()

    def tearDown(self):
        self.db.close()

    def test_01_health_check(self):
        """GET /api/health returns 200 with service status and DB connectivity."""
        res = get_health()
        self.assertEqual(res.status, "ok")
        self.assertTrue(res.database_connected)
        self.assertIsNotNone(res.version)
        self.assertIsNotNone(res.app_env)

    def test_02_list_patients_reproduces_10_cases(self):
        """GET /api/patients returns all 10 synthetic cases P-001 through P-010."""
        res = list_patients(db=self.db)
        self.assertEqual(res.meta.total, 10)
        self.assertEqual(len(res.items), 10)

        # Check stable synthetic IDs
        patient_ids = [p.id for p in res.items]
        expected_ids = [f"P-{i:03d}" for i in range(1, 11)]
        self.assertEqual(patient_ids, expected_ids)

        # Confirm all labeled synthetic
        for p in res.items:
            self.assertTrue(p.is_synthetic)
            self.assertIn("SYNTHETIC", p.synthetic_disclaimer.upper())

    def test_03_patients_pagination(self):
        """GET /api/patients with limit & offset supports pagination."""
        res_page1 = list_patients(limit=4, offset=0, db=self.db)
        self.assertEqual(len(res_page1.items), 4)
        self.assertEqual(res_page1.meta.total, 10)
        self.assertTrue(res_page1.meta.has_more)
        self.assertEqual(res_page1.items[0].id, "P-001")

        res_page2 = list_patients(limit=4, offset=4, db=self.db)
        self.assertEqual(len(res_page2.items), 4)
        self.assertEqual(res_page2.items[0].id, "P-005")

        res_page3 = list_patients(limit=4, offset=8, db=self.db)
        self.assertEqual(len(res_page3.items), 2)
        self.assertFalse(res_page3.meta.has_more)
        self.assertEqual(res_page3.items[1].id, "P-010")

    def test_04_patients_search_and_category_filter(self):
        """GET /api/patients supports text search and category filtering."""
        # Search by name
        res_search = list_patients(search="Alex", db=self.db)
        self.assertEqual(len(res_search.items), 1)
        self.assertEqual(res_search.items[0].id, "P-001")

        # Search by occupation
        res_teacher = list_patients(search="Biology Teacher", db=self.db)
        self.assertEqual(len(res_teacher.items), 1)
        self.assertEqual(res_teacher.items[0].id, "P-007")

        # Filter by Opioid category
        res_opioid = list_patients(category="Opioid", db=self.db)
        cat_ids = {p.id for p in res_opioid.items}
        self.assertIn("P-002", cat_ids)
        self.assertIn("P-007", cat_ids)

    def test_05_get_patient_dossier_valid_id(self):
        """GET /api/patients/{patient_id} returns comprehensive clinical dossier."""
        dossier = get_patient("P-001", db=self.db)
        self.assertEqual(dossier.id, "P-001")
        self.assertEqual(dossier.name, "Alex M.")
        self.assertEqual(dossier.overall_severity, "SEVERE")
        self.assertIn("SYNTHETIC RECORD", dossier.synthetic_disclaimer)
        self.assertTrue(len(dossier.substances) >= 1)
        self.assertTrue(len(dossier.triggers) >= 1)
        self.assertTrue(len(dossier.previous_interventions) >= 1)
        self.assertIsNotNone(dossier.latest_observation)
        self.assertEqual(dossier.latest_observation.readiness_stage, "CONTEMPLATION")

    def test_06_get_patient_invalid_and_non_existent_id(self):
        """Non-existent ID returns 404 with structured error response."""
        with self.assertRaises(HTTPException) as ctx:
            get_patient("P-999", db=self.db)

        self.assertEqual(ctx.exception.status_code, 404)
        detail = ctx.exception.detail
        self.assertIsInstance(detail, dict)
        self.assertEqual(detail["code"], "PATIENT_NOT_FOUND")
        self.assertIn("P-999", detail["message"])

    def test_07_get_patient_history_timeline(self):
        """GET /api/patients/{patient_id}/history returns chronologically ordered events."""
        events = get_history("P-002", db=self.db)
        self.assertGreaterEqual(len(events), 4)

        # Check chronological dates
        dates = [e.event_date for e in events]
        self.assertEqual(dates, sorted(dates))

    def test_08_get_research_papers(self):
        """GET /api/papers returns authorized clinical research papers."""
        papers = get_papers(db=self.db)
        self.assertCountEqual([p.id for p in papers], [
            "WHO-mhGAP-2023",
            "NIDA-Principles-3rd",
            "Cochrane-AUD-2025",
        ])
        titles = " ".join([p.short_title for p in papers])
        self.assertIn("WHO mhGAP", titles)
        self.assertIn("NIDA Principles", titles)
        self.assertIn("Cochrane", titles)

    def test_09_session_lifecycle_with_dev_access_policy(self):
        """POST /api/sessions and GET /api/sessions with authenticated user ownership."""
        # 1. Create a session for P-001
        create_payload = SessionCreate(
            patient_id="P-001",
            title="Alcohol Pharmacotherapy Review Session",
            mode="rag"
        )
        session_data = create_new_session(create_payload, current_user=self.test_user, db=self.db)
        session_id = session_data.id
        self.assertEqual(session_data.patient_id, "P-001")
        self.assertEqual(session_data.owner_user_id, self.test_user.id)

        # 2. Add message to session
        msg_payload = MessageCreate(
            role="user",
            content="What is the recommended first-line pharmacotherapy for Alex M. given liver elevation?",
            mode="rag",
            citation_ids=[]
        )
        saved_msg = post_message(msg_payload, session_id=session_id, current_user=self.test_user, db=self.db)
        self.assertEqual(saved_msg.session_id, session_id)
        self.assertEqual(saved_msg.role, "user")

        # 3. List messages for session
        msgs = get_messages(session_id=session_id, current_user=self.test_user, db=self.db)
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0].content, msg_payload.content)

        # 4. List sessions for this user
        session_list = get_sessions(current_user=self.test_user, db=self.db)
        self.assertTrue(any(s.id == session_id for s in session_list.items))

        # 5. Non-existent patient raises 404 when creating session
        invalid_session_create = SessionCreate(
            patient_id="P-999",
            title="Invalid Patient Session",
            mode="direct"
        )
        with self.assertRaises(HTTPException) as ctx:
            create_new_session(invalid_session_create, current_user=self.test_user, db=self.db)
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertEqual(ctx.exception.detail["code"], "PATIENT_NOT_FOUND")

    def test_10_openapi_specification_completeness(self):
        """OpenAPI 3.x schema contains all required endpoint paths and schemas."""
        spec = app.openapi()
        self.assertIn("openapi", spec)
        self.assertIn("paths", spec)

        # Check required endpoint paths in OpenAPI spec
        required_paths = [
            "/api/health",
            "/api/auth/login",
            "/api/auth/callback",
            "/api/auth/me",
            "/api/auth/logout",
            "/api/patients",
            "/api/patients/{patient_id}",
            "/api/patients/{patient_id}/history",
            "/api/papers",
            "/api/retrieval/search",
            "/api/sessions",
            "/api/sessions/{session_id}/messages",
        ]
        for path in required_paths:
            self.assertIn(path, spec["paths"], f"Missing {path} in OpenAPI paths")

        # Check schemas in OpenAPI components
        schemas = spec.get("components", {}).get("schemas", {})
        self.assertIn("PatientSummary", schemas)
        self.assertIn("PatientDossierResponse", schemas)
        self.assertIn("SessionResponse", schemas)
        self.assertIn("HealthResponse", schemas)
        self.assertIn("ErrorResponse", schemas)
        self.assertIn("UserResponse", schemas)


if __name__ == "__main__":
    unittest.main()
