"""Audit event persistence and metadata allow-list tests."""

import unittest

from sqlalchemy import select

from backend.app.database import Base, SessionLocal, engine
from backend.app.models.audit import AuditEvent
from backend.app.services.audit_service import record_event


class TestAuditLogging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def test_workflow_event_persists_only_allow_listed_metadata(self):
        with SessionLocal() as db:
            event = record_event(
                db,
                event_type="question_submitted",
                correlation_id="test-correlation-01",
                metadata={
                    "question_length": 64,
                    "mode": "rag",
                    "query": "private test question",
                    "prompt": "private prompt",
                    "token": "private token",
                },
            )
            event_id = event.event_id
            db.expire_all()
            persisted = db.scalar(select(AuditEvent).where(AuditEvent.event_id == event_id))
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted.event_metadata, {"question_length": 64, "mode": "rag"})
            self.assertNotIn("query", persisted.event_metadata)
            self.assertNotIn("prompt", persisted.event_metadata)
            self.assertNotIn("token", persisted.event_metadata)
            db.delete(persisted)
            db.commit()


if __name__ == "__main__":
    unittest.main()
