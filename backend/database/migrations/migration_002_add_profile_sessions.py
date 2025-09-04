"""
Add profile sessions table migration
"""
from sqlalchemy.orm import Session
from sqlalchemy import text
from ..migrations.manager import Migration


class AddProfileSessionsMigration(Migration):
    """Add profile sessions table for partial saves"""
    
    def __init__(self):
        super().__init__(
            name="002_add_profile_sessions",
            description="Add profile_sessions table for managing partial profile saves during assessment"
        )
    
    def up(self, db: Session) -> None:
        """Create profile_sessions table"""
        # Create the profile_sessions table
        create_table_sql = """
        CREATE TABLE profile_sessions (
            id VARCHAR(36) PRIMARY KEY,
            profile_id VARCHAR(36),
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            FOREIGN KEY (profile_id) REFERENCES candidate_profiles(id)
        );
        """
        
        # Create indexes
        create_indexes_sql = [
            "CREATE INDEX idx_session_profile_id ON profile_sessions(profile_id);",
            "CREATE INDEX idx_session_expires_at ON profile_sessions(expires_at);",
            "CREATE INDEX idx_session_created_at ON profile_sessions(created_at);"
        ]
        
        # Execute table creation
        db.execute(text(create_table_sql))
        
        # Execute index creation
        for index_sql in create_indexes_sql:
            db.execute(text(index_sql))
        
        db.commit()
        
        print("Created profile_sessions table with indexes")
    
    def down(self, db: Session) -> None:
        """Drop profile_sessions table"""
        drop_table_sql = "DROP TABLE IF EXISTS profile_sessions;"
        
        db.execute(text(drop_table_sql))
        db.commit()
        
        print("Dropped profile_sessions table")


# Create migration instance
migration = AddProfileSessionsMigration()