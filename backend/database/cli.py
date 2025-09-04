"""
Database management CLI
"""
import click
import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.migrations.manager import migration_manager
from database.config import check_database_connection, get_database_url


@click.group()
def cli():
    """Database management commands"""
    pass


@cli.command()
def status():
    """Show database and migration status"""
    click.echo("Database Status")
    click.echo("=" * 50)
    
    # Check database connection
    if check_database_connection():
        click.echo("✓ Database connection: OK")
    else:
        click.echo("✗ Database connection: FAILED")
        return
    
    click.echo(f"Database URL: {get_database_url()}")
    click.echo()
    
    # Show migration status
    status_info = migration_manager.status()
    
    click.echo("Migration Status")
    click.echo("=" * 50)
    click.echo(f"Total migrations: {status_info['total_migrations']}")
    click.echo(f"Applied: {status_info['applied_count']}")
    click.echo(f"Pending: {status_info['pending_count']}")
    
    if status_info['applied_migrations']:
        click.echo("\nApplied migrations:")
        for migration in status_info['applied_migrations']:
            click.echo(f"  ✓ {migration['name']} - {migration['applied_at']}")
    
    if status_info['pending_migrations']:
        click.echo("\nPending migrations:")
        for migration in status_info['pending_migrations']:
            click.echo(f"  • {migration['name']} - {migration['description']}")


@cli.command()
@click.option('--target', help='Target migration to migrate to')
def migrate(target):
    """Run database migrations"""
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    click.echo("Running database migrations...")
    
    try:
        applied_migrations = migration_manager.migrate(target_migration=target)
        
        if applied_migrations:
            click.echo(f"✓ Applied {len(applied_migrations)} migrations:")
            for migration_name in applied_migrations:
                click.echo(f"  ✓ {migration_name}")
        else:
            click.echo("No pending migrations to apply")
    
    except Exception as e:
        click.echo(f"✗ Migration failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--target', help='Target migration to rollback to')
@click.option('--steps', default=1, help='Number of migrations to rollback')
@click.confirmation_option(prompt='Are you sure you want to rollback migrations?')
def rollback(target, steps):
    """Rollback database migrations"""
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    click.echo("Rolling back database migrations...")
    
    try:
        rolled_back = migration_manager.rollback(target_migration=target, steps=steps)
        
        if rolled_back:
            click.echo(f"✓ Rolled back {len(rolled_back)} migrations:")
            for migration_name in rolled_back:
                click.echo(f"  ✓ {migration_name}")
        else:
            click.echo("No migrations to rollback")
    
    except Exception as e:
        click.echo(f"✗ Rollback failed: {e}")
        sys.exit(1)


@cli.command()
@click.confirmation_option(prompt='Are you sure you want to create all tables?')
def create_tables():
    """Create all database tables"""
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    try:
        migration_manager.create_all_tables()
        click.echo("✓ All tables created successfully")
    except Exception as e:
        click.echo(f"✗ Failed to create tables: {e}")
        sys.exit(1)


@cli.command()
@click.confirmation_option(prompt='Are you sure you want to drop all tables? This will delete all data!')
def drop_tables():
    """Drop all database tables"""
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    try:
        migration_manager.drop_all_tables()
        click.echo("✓ All tables dropped successfully")
    except Exception as e:
        click.echo(f"✗ Failed to drop tables: {e}")
        sys.exit(1)


@cli.command()
@click.confirmation_option(prompt='Are you sure you want to reset the database? This will delete all data!')
def reset():
    """Reset database (drop and recreate all tables)"""
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    try:
        click.echo("Dropping all tables...")
        migration_manager.drop_all_tables()
        
        click.echo("Creating all tables...")
        migration_manager.create_all_tables()
        
        click.echo("✓ Database reset successfully")
    except Exception as e:
        click.echo(f"✗ Database reset failed: {e}")
        sys.exit(1)


@cli.command()
def init():
    """Initialize database for first time use"""
    click.echo("Initializing database...")
    
    if not check_database_connection():
        click.echo("✗ Cannot connect to database")
        return
    
    try:
        # Create all tables
        migration_manager.create_all_tables()
        
        # Run any pending migrations
        applied_migrations = migration_manager.migrate()
        
        click.echo("✓ Database initialized successfully")
        
        if applied_migrations:
            click.echo(f"Applied {len(applied_migrations)} migrations:")
            for migration_name in applied_migrations:
                click.echo(f"  ✓ {migration_name}")
    
    except Exception as e:
        click.echo(f"✗ Database initialization failed: {e}")
        sys.exit(1)


@cli.command()
def test_connection():
    """Test database connection"""
    click.echo("Testing database connection...")
    
    if check_database_connection():
        click.echo("✓ Database connection successful")
        click.echo(f"Database URL: {get_database_url()}")
    else:
        click.echo("✗ Database connection failed")
        click.echo(f"Database URL: {get_database_url()}")
        sys.exit(1)


if __name__ == '__main__':
    cli()