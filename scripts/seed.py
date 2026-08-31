"""CLI script to seed sample data into Neo4j."""

from app.core.database import close_db_driver, init_db_driver
from app.services.admin_service import seed_sample_data


def main():
    driver = init_db_driver()
    if not driver:
        print("Failed to connect to Neo4j. Ensure the database is running.")
        return

    try:
        res = seed_sample_data(driver)
        print(f"Success: {res.message}")
    finally:
        close_db_driver()


if __name__ == "__main__":
    main()
