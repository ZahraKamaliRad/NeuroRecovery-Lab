# Architecture

![NeuroRecovery Lab architecture](architecture.svg)

The workflow classifies intent and mode, optionally loads a synthetic patient dossier, decides whether corpus retrieval is allowed, retrieves threshold-qualified passages, generates structured JSON, validates model citation IDs against actual retrieved/patient fact IDs, then returns an execution trace and writes allow-listed audit events. General Knowledge mode branches around corpus search; RAG and Both can retrieve. Similarity is ranking, not probability or clinical relevance.
