from celery import shared_task
from django.utils import timezone
from django.db import models, transaction
from .models import Conversion, UploadedFile, BatchOperation, BatchFile, UsageAnalytics, ExternalIntegration
import PyPDF2
import pandas as pd
import json
import os
import time
from django.core.files.base import ContentFile
from io import BytesIO
from django.contrib.auth import get_user_model

User = get_user_model()


@shared_task
def process_conversion(conversion_id):
    """
    Celery task to process file conversion
    """
    try:
        conversion = Conversion.objects.get(id=conversion_id)
        conversion.status = 'processing'
        conversion.save(update_fields=['status'])
        
        start_time = time.time()
        
        # Get the uploaded file
        source_file = conversion.source_file
        user = source_file.owner
        
        # Determine processing based on file type and target format
        result_data = None
        
        if source_file.file_format.lower() == 'pdf':
            result_data = process_pdf_conversion(source_file, conversion.target_format)
        elif source_file.file_format.lower() in ['xlsx', 'xls']:
            result_data = process_excel_conversion(source_file, conversion.target_format)
        elif source_file.file_format.lower() == 'csv':
            result_data = process_csv_conversion(source_file, conversion.target_format)
        else:
            raise ValueError(f"Unsupported file format: {source_file.file_format}")
        
        if result_data:
            # Save the converted file
            filename = f"{os.path.splitext(source_file.original_name)[0]}.{conversion.target_format}"
            conversion.result_file.save(filename, ContentFile(result_data))
            
            # Update page count and user usage
            pages_used = conversion.pages_processed or 1
            user.increment_pages_used(pages_used)
            
            # Mark as completed
            conversion.status = 'completed'
            conversion.completed_at = timezone.now()
            conversion.processing_time_seconds = time.time() - start_time
            conversion.save(update_fields=['status', 'completed_at', 'processing_time_seconds'])
            
            return f"Conversion {conversion_id} completed successfully"
        else:
            raise ValueError("No data generated from conversion")
            
    except Conversion.DoesNotExist:
        return f"Conversion {conversion_id} not found"
    except Exception as e:
        try:
            conversion = Conversion.objects.get(id=conversion_id)
            conversion.status = 'failed'
            conversion.error_message = str(e)
            conversion.completed_at = timezone.now()
            conversion.save(update_fields=['status', 'error_message', 'completed_at'])
        except:
            pass
        return f"Conversion {conversion_id} failed: {str(e)}"


def process_pdf_conversion(source_file, target_format):
    """Process PDF to various formats"""
    try:
        with source_file.file.open('rb') as pdf_file:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text_content = ""
            page_count = len(pdf_reader.pages)
            
            # Extract text from all pages
            for page in pdf_reader.pages:
                text_content += page.extract_text() + "\n"
            
            # Update page count in conversion
            conversion = source_file.conversions.filter(target_format=target_format).first()
            if conversion:
                conversion.pages_processed = page_count
                conversion.save(update_fields=['pages_processed'])
            
            # Convert to requested format
            if target_format == 'json':
                data = {
                    'filename': source_file.original_name,
                    'page_count': page_count,
                    'content': text_content,
                    'extraction_date': timezone.now().isoformat()
                }
                return json.dumps(data, indent=2).encode('utf-8')
            
            elif target_format == 'csv':
                # Simple CSV with page number and content
                lines = text_content.split('\n')
                df = pd.DataFrame({
                    'page': [i // 50 + 1 for i in range(len(lines))],  # Rough page estimation
                    'content': lines
                })
                return df.to_csv(index=False).encode('utf-8')
            
            elif target_format == 'xlsx':
                lines = text_content.split('\n')
                df = pd.DataFrame({
                    'page': [i // 50 + 1 for i in range(len(lines))],
                    'content': lines
                })
                buffer = BytesIO()
                df.to_excel(buffer, index=False, engine='openpyxl')
                return buffer.getvalue()
            
            elif target_format == 'qbo':
                # Basic QBO-like format (simplified)
                qbo_data = f"""OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX>
<SIGNONMSGSRSV1>
<SONRS>
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<DTSERVER>{timezone.now().strftime('%Y%m%d%H%M%S')}
<LANGUAGE>ENG
</SONRS>
</SIGNONMSGSRSV1>
<BANKMSGSRSV1>
<STMTTRNRS>
<TRNUID>1
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<STMTRS>
<CURDEF>USD
<BANKACCTFROM>
<BANKID>123456789
<ACCTID>123456789123456
<ACCTTYPE>CHECKING
</BANKACCTFROM>
<BANKTRANLIST>
<DTSTART>{timezone.now().strftime('%Y%m%d')}
<DTEND>{timezone.now().strftime('%Y%m%d')}

<!-- Extracted content from PDF: {source_file.original_name} -->
<!-- {text_content[:500]}... -->

</BANKTRANLIST>
</STMTRS>
</STMTTRNRS>
</BANKMSGSRSV1>
</OFX>"""
                return qbo_data.encode('utf-8')
            
    except Exception as e:
        raise ValueError(f"PDF processing failed: {str(e)}")


def process_excel_conversion(source_file, target_format):
    """Process Excel files to other formats"""
    try:
        with source_file.file.open('rb') as excel_file:
            df = pd.read_excel(excel_file, engine='openpyxl')
            
            if target_format == 'csv':
                return df.to_csv(index=False).encode('utf-8')
            
            elif target_format == 'json':
                return df.to_json(orient='records', indent=2).encode('utf-8')
            
            elif target_format == 'xlsx':
                buffer = BytesIO()
                df.to_excel(buffer, index=False, engine='openpyxl')
                return buffer.getvalue()
            
            # Add QBO conversion logic here if needed
            
    except Exception as e:
        raise ValueError(f"Excel processing failed: {str(e)}")


def process_csv_conversion(source_file, target_format):
    """Process CSV files to other formats"""
    try:
        with source_file.file.open('r') as csv_file:
            df = pd.read_csv(csv_file)
            
            if target_format == 'xlsx':
                buffer = BytesIO()
                df.to_excel(buffer, index=False, engine='openpyxl')
                return buffer.getvalue()
            
            elif target_format == 'json':
                return df.to_json(orient='records', indent=2).encode('utf-8')
            
            # Add QBO conversion logic here if needed
            
    except Exception as e:
        raise ValueError(f"CSV processing failed: {str(e)}")


@shared_task
def process_batch_conversion(batch_id):
    """
    Celery task to process batch file conversions
    """
    try:
        batch = BatchOperation.objects.get(id=batch_id)
        batch.status = 'processing'
        batch.save(update_fields=['status'])
        
        start_time = time.time()
        completed_count = 0
        failed_count = 0
        error_messages = []
        
        # Process each file in the batch
        for batch_file in batch.files.all():
            try:
                if batch_file.conversion:
                    # Process the individual conversion
                    conversion_result = process_conversion(str(batch_file.conversion.id))
                    if conversion_result == 'completed':
                        completed_count += 1
                    else:
                        failed_count += 1
                        error_messages.append(f"Failed to convert {batch_file.original_name}")
                else:
                    failed_count += 1
                    error_messages.append(f"No conversion found for {batch_file.original_name}")
                    
            except Exception as e:
                failed_count += 1
                error_messages.append(f"Error processing {batch_file.original_name}: {str(e)}")
        
        # Update batch status
        batch.completed_files = completed_count
        batch.failed_files = failed_count
        batch.error_messages = error_messages
        batch.processing_time_seconds = time.time() - start_time
        batch.completed_at = timezone.now()
        
        if failed_count == 0:
            batch.status = 'completed'
        elif completed_count > 0:
            batch.status = 'partial'
        else:
            batch.status = 'failed'
        
        batch.save(update_fields=[
            'completed_files', 'failed_files', 'error_messages',
            'processing_time_seconds', 'completed_at', 'status'
        ])
        
        # Update user analytics
        update_user_analytics(batch.owner, batch_operations=1)
        
        return batch.status
        
    except BatchOperation.DoesNotExist:
        return 'failed'
    except Exception as e:
        # Update batch status to failed
        try:
            batch = BatchOperation.objects.get(id=batch_id)
            batch.status = 'failed'
            batch.error_messages = [f'Batch processing failed: {str(e)}']
            batch.completed_at = timezone.now()
            batch.save(update_fields=['status', 'error_messages', 'completed_at'])
        except:
            pass
        return 'failed'


@shared_task
def update_user_analytics(user_id, **metrics):
    """
    Update daily usage analytics for a user
    """
    try:
        user = User.objects.get(id=user_id)
        today = timezone.now().date()
        
        analytics, created = UsageAnalytics.objects.get_or_create(
            user=user,
            date=today,
            defaults=metrics
        )
        
        if not created:
            # Update existing analytics
            for metric, value in metrics.items():
                current_value = getattr(analytics, metric, 0)
                setattr(analytics, metric, current_value + value)
            analytics.save()
        
        return True
        
    except User.DoesNotExist:
        return False
    except Exception as e:
        print(f"Error updating analytics: {str(e)}")
        return False


@shared_task
def calculate_daily_analytics():
    """
    Calculate and aggregate daily analytics for all users
    """
    today = timezone.now().date()
    yesterday = today - timezone.timedelta(days=1)
    
    # Get all users who had activity yesterday
    users_with_activity = User.objects.filter(
        files__created_at__date=yesterday
    ).distinct()
    
    for user in users_with_activity:
        # Calculate metrics for yesterday
        files_uploaded = UploadedFile.objects.filter(
            owner=user,
            created_at__date=yesterday
        ).count()
        
        conversions = Conversion.objects.filter(
            source_file__owner=user,
            started_at__date=yesterday
        )
        
        files_converted = conversions.filter(status='completed').count()
        pages_processed = conversions.aggregate(
            total=models.Sum('pages_processed')
        )['total'] or 0
        
        total_file_size = UploadedFile.objects.filter(
            owner=user,
            created_at__date=yesterday
        ).aggregate(
            total=models.Sum('size_bytes')
        )['total'] or 0
        
        # Convert to MB
        total_file_size_mb = total_file_size / (1024 * 1024)
        
        # Format-specific conversions
        format_counts = conversions.values('target_format').annotate(
            count=models.Count('id')
        )
        
        pdf_conversions = 0
        excel_conversions = 0
        csv_conversions = 0
        json_conversions = 0
        qbo_conversions = 0
        
        for fmt in format_counts:
            if fmt['target_format'] == 'pdf':
                pdf_conversions = fmt['count']
            elif fmt['target_format'] in ['xlsx', 'xls']:
                excel_conversions = fmt['count']
            elif fmt['target_format'] == 'csv':
                csv_conversions = fmt['count']
            elif fmt['target_format'] == 'json':
                json_conversions = fmt['count']
            elif fmt['target_format'] == 'qbo':
                qbo_conversions = fmt['count']
        
        # Performance metrics
        avg_processing_time = conversions.filter(
            processing_time_seconds__isnull=False
        ).aggregate(
            avg=models.Avg('processing_time_seconds')
        )['avg'] or 0
        
        failed_conversions = conversions.filter(status='failed').count()
        
        # External integrations
        external_exports = ExternalIntegration.objects.filter(
            owner=user,
            created_at__date=yesterday
        ).count()
        
        # Template usage (placeholder for future implementation)
        template_usage = 0
        
        # Batch operations
        batch_operations = BatchOperation.objects.filter(
            owner=user,
            created_at__date=yesterday
        ).count()
        
        # Create or update analytics record
        analytics, created = UsageAnalytics.objects.get_or_create(
            user=user,
            date=yesterday,
            defaults={
                'files_uploaded': files_uploaded,
                'files_converted': files_converted,
                'pages_processed': pages_processed,
                'total_file_size_mb': total_file_size_mb,
                'pdf_conversions': pdf_conversions,
                'excel_conversions': excel_conversions,
                'csv_conversions': csv_conversions,
                'json_conversions': json_conversions,
                'qbo_conversions': qbo_conversions,
                'avg_processing_time': avg_processing_time,
                'failed_conversions': failed_conversions,
                'external_exports': external_exports,
                'template_usage': template_usage,
                'batch_operations': batch_operations,
            }
        )
    
    return True


@shared_task
def cleanup_old_files():
    """
    Clean up old uploaded and converted files (older than 30 days)
    """
    cutoff_date = timezone.now() - timezone.timedelta(days=30)
    
    # Delete old uploaded files
    old_files = UploadedFile.objects.filter(created_at__lt=cutoff_date)
    deleted_count = 0
    
    for file_obj in old_files:
        try:
            # Delete physical file
            if file_obj.file and os.path.exists(file_obj.file.path):
                os.remove(file_obj.file.path)
            
            # Delete conversions and their result files
            for conversion in file_obj.conversions.all():
                if conversion.result_file and os.path.exists(conversion.result_file.path):
                    os.remove(conversion.result_file.path)
                conversion.delete()
            
            # Delete the file record
            file_obj.delete()
            deleted_count += 1
            
        except Exception as e:
            print(f"Error deleting file {file_obj.id}: {str(e)}")
    
    return f"Deleted {deleted_count} old files"
