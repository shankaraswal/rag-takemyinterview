"""
Migration 003: Add sessions table for session management
"""
from datetime import datetime
from sqlalchemy import text
from database.connection import get_engine


def upgrade():
    """Apply migration"""
    engine = get_engine()
    
    with engine.connect() as conn:
        # Create sessions table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sessions (
                id VARCHAR(36) PRIMARY KEY,
                data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                expires_at TIMESTAMP NOT NULL
            )
        """))
        
        # Create indexes for sessions table
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_session_expires_at ON sessions(expires_at)
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_session_created_at ON sessions(created_at)
        """))
        
        # Update profile_sessions table if it exists (add indexes)
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_profile_session_profile_id ON profile_sessions(profile_id)
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_profile_session_expires_at ON profile_sessions(expires_at)
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_profile_session_created_at ON profile_sessions(created_at)
        """))
        
        conn.commit()
        print("Migration 003: Sessions table created successfully")


def downgrade():
    """Rollback migration"""
    engine = get_engine()
    
    with engine.connect() as conn:
        # Drop sessions table
        conn.execute(text("DROP TABLE IF EXISTS sessions"))
        
        # Drop indexes from profile_sessions table
        conn.execute(text("DROP INDEX IF EXISTS idx_profile_session_profile_id"))
        conn.execute(text("DROP INDEX IF EXISTS idx_profile_session_expires_at"))
        conn.execute(text("DROP INDEX IF EXISTS idx_profile_session_created_at"))
        
        conn.commit()
        print("Migration 003: Sessions table dropped successfully")


if __name__ == "__main__":
    upgrade()