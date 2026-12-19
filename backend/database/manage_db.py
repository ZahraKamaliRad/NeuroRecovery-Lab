"""
NeuroRecovery Lab - Database Management & Migration Runner (Batch 02)
Supports running PostgreSQL SQL migrations, seed scripts, and verification checks.
Configuration loaded strictly from environment variables.
"""

import sys
import os
import subprocess
from pathlib import Path
from typing import List, Tuple

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.database.connection import get_db_config, load_env_file

load_env_file()

BASE_DIR = Path(__file__).resolve().parent
MIGRATIONS_DIR = BASE_DIR / "migrations"
SEEDS_DIR = BASE_DIR / "seeds"
QUERIES_DIR = BASE_DIR / "queries"


def read_sql_file(filepath: Path) -> str:
    """Reads SQL content from a file."""
    if not filepath.exists():
        raise FileNotFoundError(f"SQL file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def execute_sql_postgres(sql_content: str, description: str) -> bool:
    """
    Attempts to execute SQL against PostgreSQL using available drivers or psql.
    """
    config = get_db_config()
    print(f"[*] Executing {description} on {config['user']}@{config['host']}:{config['port']}/{config['database']}...")

    # Strategy 1: psycopg (v3)
    try:
        import psycopg
        with psycopg.connect(
            host=config["host"],
            port=config["port"],
            dbname=config["database"],
            user=config["user"],
            password=config["password"]
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(sql_content)
            conn.commit()
        print(f"[+] Success: {description} executed via psycopg.")
        return True
    except ImportError:
        pass
    except Exception as e:
        print(f"[-] psycopg execution error: {e}")
        return False

    # Strategy 2: psycopg2
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=config["host"],
            port=config["port"],
            dbname=config["database"],
            user=config["user"],
            password=config["password"]
        )
        with conn.cursor() as cur:
            cur.execute(sql_content)
        conn.commit()
        conn.close()
        print(f"[+] Success: {description} executed via psycopg2.")
        return True
    except ImportError:
        pass
    except Exception as e:
        print(f"[-] psycopg2 execution error: {e}")
        return False

    # Strategy 3: psql CLI binary
    try:
        env = os.environ.copy()
        if config["password"]:
            env["PGPASSWORD"] = config["password"]
        cmd = [
            "psql",
            "-h", config["host"],
            "-p", str(config["port"]),
            "-U", config["user"],
            "-d", config["database"],
            "-c", sql_content
        ]
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"[+] Success: {description} executed via psql CLI.")
            return True
        else:
            print(f"[-] psql CLI error: {result.stderr.strip()}")
            return False
    except FileNotFoundError:
        pass

    print("[!] No active PostgreSQL driver (psycopg, psycopg2) or psql executable found.")
    print("    Database credentials configured: " + f"{config['user']}@{config['host']}:{config['port']}/{config['database']}")
    print("    Install driver with: pip install psycopg[binary]")
    return False


def run_migrations() -> None:
    """Runs all forward SQL migrations in order."""
    migrations = [
        ("001_create_patient_tables.sql", "Migration 001 (Tables & Schema)"),
        ("002_create_indexes_and_views.sql", "Migration 002 (Indexes & Views)"),
        ("003_semantic_retrieval.sql", "Migration 003 (pgvector Semantic Retrieval)"),
    ]
    for filename, desc in migrations:
        path = MIGRATIONS_DIR / filename
        sql = read_sql_file(path)
        execute_sql_postgres(sql, desc)


def run_rollback() -> None:
    """Runs rollback SQL migrations in reverse order."""
    rollbacks = [
        ("down_003_semantic_retrieval.sql", "Rollback 003 (pgvector Retrieval)"),
        ("down_002_drop_indexes_and_views.sql", "Rollback 002 (Drop Indexes & Views)"),
        ("down_001_drop_patient_tables.sql", "Rollback 001 (Drop Tables & Schema)"),
    ]
    for filename, desc in rollbacks:
        path = MIGRATIONS_DIR / filename
        sql = read_sql_file(path)
        execute_sql_postgres(sql, desc)


def run_seed() -> None:
    """Runs the synthetic patient seed dataset."""
    seed_file = SEEDS_DIR / "001_seed_synthetic_patients.sql"
    sql = read_sql_file(seed_file)
    execute_sql_postgres(sql, "Seed Dataset (10 Synthetic Patients P-001..P-010)")


def verify_offline_dataset() -> bool:
    """
    Performs comprehensive verification of the SQL files without requiring a live database server:
    1. Checks presence and syntax validity of migrations and seeds.
    2. Verifies all 10 synthetic patient IDs (P-001 through P-010).
    3. Verifies referential integrity across child tables.
    4. Verifies chronological consistency for all events.
    5. Confirms 100% of records are labeled synthetic.
    """
    from backend.tests.test_patient_data_model import run_offline_verification
    return run_offline_verification()


def main():
    if len(sys.argv) < 2:
        print("NeuroRecovery Lab - Database Management CLI")
        print("Usage:")
        print("  python -m backend.database.manage_db migrate    # Apply migrations")
        print("  python -m backend.database.manage_db rollback   # Revert migrations")
        print("  python -m backend.database.manage_db seed       # Seed 10 synthetic cases")
        print("  python -m backend.database.manage_db verify     # Verify dataset integrity")
        sys.exit(0)

    action = sys.argv[1].lower()
    if action == "migrate":
        run_migrations()
    elif action == "rollback":
        run_rollback()
    elif action == "seed":
        run_seed()
    elif action == "verify":
        success = verify_offline_dataset()
        sys.exit(0 if success else 1)
    else:
        print(f"Unknown action: {action}")
        sys.exit(1)


if __name__ == "__main__":
    main()
