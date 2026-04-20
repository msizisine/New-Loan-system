"""
Database backup script for PostgreSQL databases.
Run this script to create automated backups of the database.
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path
from decouple import config

# Configuration
DB_NAME = config('DB_NAME', default='sa_lending_db')
DB_USER = config('DB_USER', default='postgres')
DB_PASSWORD = config('DB_PASSWORD', default='')
DB_HOST = config('DB_HOST', default='localhost')
DB_PORT = config('DB_PORT', default='5432', cast=int)

BACKUP_DIR = Path(__file__).parent / 'backups'
BACKUP_DIR.mkdir(exist_ok=True)

# Number of backups to keep
BACKUP_RETENTION_DAYS = 7


def create_backup():
    """Create a database backup using pg_dump"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = BACKUP_DIR / f'{DB_NAME}_{timestamp}.sql'
    
    # Set PGPASSWORD environment variable for pg_dump
    env = os.environ.copy()
    env['PGPASSWORD'] = DB_PASSWORD
    
    try:
        # Run pg_dump command
        command = [
            'pg_dump',
            '-h', DB_HOST,
            '-p', str(DB_PORT),
            '-U', DB_USER,
            '-d', DB_NAME,
            '-f', str(backup_file),
            '--no-password',
            '--format=plain',
            '--verbose'
        ]
        
        subprocess.run(command, env=env, check=True)
        print(f"Backup created successfully: {backup_file}")
        
        # Compress the backup
        compress_backup(backup_file)
        
        # Clean old backups
        clean_old_backups()
        
    except subprocess.CalledProcessError as e:
        print(f"Error creating backup: {e}")
        raise
    except Exception as e:
        print(f"Unexpected error: {e}")
        raise


def compress_backup(backup_file):
    """Compress the backup file using gzip"""
    compressed_file = backup_file.with_suffix('.sql.gz')
    try:
        subprocess.run(['gzip', str(backup_file)], check=True)
        print(f"Backup compressed: {compressed_file}")
    except subprocess.CalledProcessError as e:
        print(f"Error compressing backup: {e}")


def clean_old_backups():
    """Remove backups older than BACKUP_RETENTION_DAYS"""
    from datetime import timedelta
    
    cutoff_date = datetime.now() - timedelta(days=BACKUP_RETENTION_DAYS)
    
    for backup_file in BACKUP_DIR.glob('*.sql.gz'):
        file_date = datetime.fromtimestamp(backup_file.stat().st_mtime)
        if file_date < cutoff_date:
            backup_file.unlink()
            print(f"Removed old backup: {backup_file}")


def restore_backup(backup_file):
    """Restore a database from a backup file"""
    env = os.environ.copy()
    env['PGPASSWORD'] = DB_PASSWORD
    
    try:
        # Decompress if needed
        if backup_file.suffix == '.gz':
            decompressed_file = backup_file.with_suffix('.sql')
            subprocess.run(['gunzip', '-k', str(backup_file)], check=True)
            backup_file = decompressed_file
        
        command = [
            'psql',
            '-h', DB_HOST,
            '-p', str(DB_PORT),
            '-U', DB_USER,
            '-d', DB_NAME,
            '-f', str(backup_file)
        ]
        
        subprocess.run(command, env=env, check=True)
        print(f"Database restored from: {backup_file}")
        
    except subprocess.CalledProcessError as e:
        print(f"Error restoring backup: {e}")
        raise


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'restore':
        if len(sys.argv) > 2:
            restore_backup(Path(sys.argv[2]))
        else:
            print("Usage: python backup_database.py restore <backup_file>")
    else:
        create_backup()
