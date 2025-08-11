"""
Management command to clean up old data
"""
import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from support.utils import clean_old_security_logs, clean_old_feedback, clean_old_tickets
from conversions.models import Conversion
from django.conf import settings
import os

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Clean up old data including files, logs, and records'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--security-logs-days',
            type=int,
            default=90,
            help='Days to keep security logs (default: 90)'
        )
        parser.add_argument(
            '--feedback-days',
            type=int,
            default=365,
            help='Days to keep feedback records (default: 365)'
        )
        parser.add_argument(
            '--tickets-days',
            type=int,
            default=730,
            help='Days to keep closed tickets (default: 730)'
        )
        parser.add_argument(
            '--conversion-files-days',
            type=int,
            default=30,
            help='Days to keep conversion files (default: 30)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting data cleanup...'))
        
        dry_run = options['dry_run']
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No data will be deleted'))
        
        total_cleaned = 0
        
        # Clean security logs
        try:
            self.stdout.write('Cleaning old security logs...')
            if not dry_run:
                cleaned = clean_old_security_logs(options['security_logs_days'])
                total_cleaned += cleaned
                self.stdout.write(f'  Cleaned {cleaned} security log entries')
            else:
                self.stdout.write(f'  Would clean security logs older than {options["security_logs_days"]} days')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error cleaning security logs: {e}'))
        
        # Clean feedback records
        try:
            self.stdout.write('Cleaning old feedback records...')
            if not dry_run:
                cleaned = clean_old_feedback(options['feedback_days'])
                total_cleaned += cleaned
                self.stdout.write(f'  Cleaned {cleaned} feedback records')
            else:
                self.stdout.write(f'  Would clean feedback older than {options["feedback_days"]} days')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error cleaning feedback: {e}'))
        
        # Clean old tickets
        try:
            self.stdout.write('Cleaning old closed tickets...')
            if not dry_run:
                cleaned = clean_old_tickets(options['tickets_days'])
                total_cleaned += cleaned
                self.stdout.write(f'  Cleaned {cleaned} closed tickets')
            else:
                self.stdout.write(f'  Would clean closed tickets older than {options["tickets_days"]} days')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error cleaning tickets: {e}'))
        
        # Clean old conversion files
        try:
            self.stdout.write('Cleaning old conversion files...')
            cleaned_files = self.clean_old_conversion_files(options['conversion_files_days'], dry_run)
            total_cleaned += cleaned_files
            if not dry_run:
                self.stdout.write(f'  Cleaned {cleaned_files} conversion files')
            else:
                self.stdout.write(f'  Would clean conversion files older than {options["conversion_files_days"]} days')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error cleaning conversion files: {e}'))
        
        # Clean orphaned files
        try:
            self.stdout.write('Cleaning orphaned files...')
            cleaned_orphans = self.clean_orphaned_files(dry_run)
            total_cleaned += cleaned_orphans
            if not dry_run:
                self.stdout.write(f'  Cleaned {cleaned_orphans} orphaned files')
            else:
                self.stdout.write(f'  Would clean orphaned files')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error cleaning orphaned files: {e}'))
        
        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS(f'Data cleanup completed! Total items cleaned: {total_cleaned}')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('Dry run completed. Use --dry-run=false to actually clean data.')
            )
    
    def clean_old_conversion_files(self, days, dry_run=False):
        """Clean old conversion files from storage"""
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Get old conversions
        old_conversions = Conversion.objects.filter(created_at__lt=cutoff_date)
        
        if dry_run:
            return old_conversions.count()
        
        cleaned_count = 0
        
        for conversion in old_conversions:
            try:
                # Delete input file
                if conversion.input_file and os.path.exists(conversion.input_file.path):
                    os.remove(conversion.input_file.path)
                    cleaned_count += 1
                
                # Delete output file
                if conversion.output_file and os.path.exists(conversion.output_file.path):
                    os.remove(conversion.output_file.path)
                    cleaned_count += 1
                
                # Delete the conversion record
                conversion.delete()
                
            except Exception as e:
                logger.error(f'Error deleting conversion {conversion.id}: {e}')
        
        return cleaned_count
    
    def clean_orphaned_files(self, dry_run=False):
        """Clean files that don't have corresponding database records"""
        media_root = settings.MEDIA_ROOT
        cleaned_count = 0
        
        if not os.path.exists(media_root):
            return 0
        
        # Get all file paths from database
        conversion_files = set()
        for conversion in Conversion.objects.all():
            if conversion.input_file:
                conversion_files.add(os.path.abspath(conversion.input_file.path))
            if conversion.output_file:
                conversion_files.add(os.path.abspath(conversion.output_file.path))
        
        # Walk through media directory
        for root, dirs, files in os.walk(media_root):
            for file in files:
                file_path = os.path.abspath(os.path.join(root, file))
                
                # Skip if file is referenced in database
                if file_path in conversion_files:
                    continue
                
                # Skip system files
                if file.startswith('.') or file in ['__init__.py', 'README.md']:
                    continue
                
                if not dry_run:
                    try:
                        os.remove(file_path)
                        cleaned_count += 1
                    except Exception as e:
                        logger.error(f'Error deleting orphaned file {file_path}: {e}')
                else:
                    cleaned_count += 1
        
        return cleaned_count
