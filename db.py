import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Open a connection to PostgreSQL using the DATABASE_URL setting."""
    return psycopg2.connect(os.environ["postgresql://univ_db_xos9_user:7y4lC4udDN4WYF7sqsh8yC40ApTswtTB@dpg-dc7lcgjl550s738vr6hg-a/univ_db_xos9"], cursor_factory=RealDictCursor)
