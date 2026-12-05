"""python -m app.scripts.seed  -> seeds skills, jobs, questions, resources and demo accounts."""
from app.database.session import SessionLocal
from app.seed.seed_runner import run_seed

if __name__ == "__main__":
    with SessionLocal() as db:
        print("Seed summary:", run_seed(db))
