"""
Database migration manager
"""
import os
import importlib
from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, DateTime, Text, Integer, create_engine
from sqlalchemy.sql import func

from ..config import Base, engine, SessionLocal


class MigrationRecord(Base):
    """Table to track applied migrations"""
    __tablename__ = "migration_history"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    migration_name = Column(String(255), nullable=False, unique=True)
    applied_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    description = Column(Text, nullable=True)


class Migration:
    """Base migration class"""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
    
    def up(self, db: Session) -> None:
        """Apply the migration"""
        raise NotImplementedError("Migration must implement up() method")
    
    def down(self, db: Session) -> None:
        """Rollback the migration"""
        raise NotImplementedError("Migration must implement down() method")


class MigrationManager:
    """Manages database migrations"""
    
    def __init__(self):
        self.migrations_dir = os.path.dirname(__file__)
        self.migrations: List[Migration] = []
        self._load_migrations()
    
    def _load_migrations(self):
        """Load all migration files"""
        migration_files = [
            f for f in os.listdir(self.migrations_dir)
            if f.startswith('migration_') and f.endswith('.py')
        ]
        
        migration_files.sort()  # Ensure migrations run in order
        
        for migration_file in migration_files:
            module_name = migration_file[:-3]  # Remove .py extension
            try:
                module = importlib.import_module(f'database.migrations.{module_name}')
                if hasattr(module, 'migration'):
                    self.migrations.append(module.migration)
            except ImportError as e:
                print(f"Failed to load migration {migration_file}: {e}")
    
    def _ensure_migration_table(self):
        """Ensure migration history table exists"""
        MigrationRecord.metadata.create_all(bind=engine)
    
    def _get_applied_migrations(self, db: Session) -> List[str]:
        """Get list of applied migration names"""
        try:
            applied = db.query(MigrationRecord.migration_name).all()
            return [name[0] for name in applied]
        except Exception:
            # Table might not exist yet
            return []
    
    def _record_migration(self, db: Session, migration: Migration):
        """Record a migration as applied"""
        record = MigrationRecord(
            migration_name=migration.name,
            description=migration.description
        )
        db.add(record)
        db.commit()
    
    def _remove_migration_record(self, db: Session, migration_name: str):
        """Remove migration record"""
        db.query(MigrationRecord).filter(
            MigrationRecord.migration_name == migration_name
        ).delete()
        db.commit()
    
    def get_pending_migrations(self) -> List[Migration]:
        """Get list of pending migrations"""
        self._ensure_migration_table()
        
        with SessionLocal() as db:
            applied_migrations = self._get_applied_migrations(db)
        
        pending = []
        for migration in self.migrations:
            if migration.name not in applied_migrations:
                pending.append(migration)
        
        return pending
    
    def get_applied_migrations(self) -> List[Dict[str, Any]]:
        """Get list of applied migrations with details"""
        self._ensure_migration_table()
        
        with SessionLocal() as db:
            records = db.query(MigrationRecord).order_by(MigrationRecord.applied_at).all()
            return [
                {
                    'name': record.migration_name,
                    'description': record.description,
                    'applied_at': record.applied_at
                }
                for record in records
            ]
    
    def migrate(self, target_migration: str = None) -> List[str]:
        """Run pending migrations up to target migration"""
        self._ensure_migration_table()
        
        pending_migrations = self.get_pending_migrations()
        applied_migrations = []
        
        with SessionLocal() as db:
            try:
                for migration in pending_migrations:
                    if target_migration and migration.name == target_migration:
                        break
                    
                    print(f"Applying migration: {migration.name}")
                    migration.up(db)
                    self._record_migration(db, migration)
                    applied_migrations.append(migration.name)
                    print(f"✓ Applied migration: {migration.name}")
                
                return applied_migrations
            
            except Exception as e:
                db.rollback()
                print(f"Migration failed: {e}")
                raise e
    
    def rollback(self, target_migration: str = None, steps: int = 1) -> List[str]:
        """Rollback migrations"""
        self._ensure_migration_table()
        
        with SessionLocal() as db:
            applied_migrations = self._get_applied_migrations(db)
            
            # Find migrations to rollback
            migrations_to_rollback = []
            
            if target_migration:
                # Rollback to specific migration
                for migration in reversed(self.migrations):
                    if migration.name in applied_migrations:
                        migrations_to_rollback.append(migration)
                        if migration.name == target_migration:
                            break
            else:
                # Rollback specified number of steps
                applied_migration_objects = [
                    m for m in reversed(self.migrations) 
                    if m.name in applied_migrations
                ]
                migrations_to_rollback = applied_migration_objects[:steps]
            
            rolled_back = []
            
            try:
                for migration in migrations_to_rollback:
                    print(f"Rolling back migration: {migration.name}")
                    migration.down(db)
                    self._remove_migration_record(db, migration.name)
                    rolled_back.append(migration.name)
                    print(f"✓ Rolled back migration: {migration.name}")
                
                return rolled_back
            
            except Exception as e:
                db.rollback()
                print(f"Rollback failed: {e}")
                raise e
    
    def status(self) -> Dict[str, Any]:
        """Get migration status"""
        self._ensure_migration_table()
        
        pending = self.get_pending_migrations()
        applied = self.get_applied_migrations()
        
        return {
            'total_migrations': len(self.migrations),
            'applied_count': len(applied),
            'pending_count': len(pending),
            'applied_migrations': applied,
            'pending_migrations': [
                {'name': m.name, 'description': m.description} 
                for m in pending
            ]
        }
    
    def create_all_tables(self):
        """Create all tables (for initial setup)"""
        print("Creating all database tables...")
        Base.metadata.create_all(bind=engine)
        print("✓ All tables created")
    
    def drop_all_tables(self):
        """Drop all tables (for testing)"""
        print("Dropping all database tables...")
        Base.metadata.drop_all(bind=engine)
        print("✓ All tables dropped")


# Create global migration manager instance
migration_manager = MigrationManager()