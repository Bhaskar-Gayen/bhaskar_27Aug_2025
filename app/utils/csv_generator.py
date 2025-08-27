import csv
import os
from typing import List, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class CSVGenerator:
    """Utility class for generating CSV reports"""
    
    @staticmethod
    def generate_store_report_csv(report_data: List[Dict], output_path: str = None) -> str:
        """
        Generate CSV file from store report data
        
        Args:
            report_data: List of dictionaries containing store metrics
            output_path: Optional custom output path
            
        Returns:
            str: Path to the generated CSV file
        """
        
        if not report_data:
            raise ValueError("No report data provided")
        
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"store_report_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
        
        fieldnames = [
            'store_id',
            'uptime_last_hour',
            'uptime_last_day', 
            'uptime_last_week',
            'downtime_last_hour',
            'downtime_last_day',
            'downtime_last_week'
        ]
        
        try:
            with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                
                for row in report_data:
                    clean_row = CSVGenerator._clean_row_data(row, fieldnames)
                    writer.writerow(clean_row)
            
            logger.info(f"Successfully generated CSV report: {output_path}")
            logger.info(f"Total stores processed: {len(report_data)}")
            
            return output_path
            
        except Exception as e:
            logger.error(f"Error generating CSV file: {str(e)}")
            raise
    
    @staticmethod
    def _clean_row_data(row: Dict, fieldnames: List[str]) -> Dict:
        """
        Clean and validate row data before writing to CSV
        
        Args:
            row: Dictionary containing row data
            fieldnames: List of expected field names
            
        Returns:
            Dict: Cleaned row data
        """
        clean_row = {}
        
        for field in fieldnames:
            if field in row:
                value = row[field]
                
                if field != 'store_id':
                    try:
                        clean_row[field] = round(float(value), 2) if value is not None else 0.0
                    except (ValueError, TypeError):
                        logger.warning(f"Invalid numeric value for {field}: {value}. Setting to 0.0")
                        clean_row[field] = 0.0
                else:
                    clean_row[field] = str(value) if value is not None else ""
            else:
                if field == 'store_id':
                    clean_row[field] = ""
                else:
                    clean_row[field] = 0.0
                    
                logger.warning(f"Missing field {field} in row data. Using default value.")
        
        return clean_row
    
    @staticmethod
    def validate_report_data(report_data: List[Dict]) -> bool:
        """
        Validate report data structure
        
        Args:
            report_data: List of dictionaries to validate
            
        Returns:
            bool: True if data is valid
        """
        required_fields = [
            'store_id',
            'uptime_last_hour',
            'uptime_last_day',
            'uptime_last_week', 
            'downtime_last_hour',
            'downtime_last_day',
            'downtime_last_week'
        ]
        
        if not isinstance(report_data, list):
            logger.error("Report data must be a list")
            return False
        
        if not report_data:
            logger.warning("Report data is empty")
            return False
        
        for i, row in enumerate(report_data):
            if not isinstance(row, dict):
                logger.error(f"Row {i} is not a dictionary")
                return False
            
            if 'store_id' not in row:
                logger.error(f"Row {i} missing required field 'store_id'")
                return False
        
        logger.info(f"Report data validation passed. {len(report_data)} rows validated.")
        return True
    
    @staticmethod
    def generate_csv_with_summary(report_data: List[Dict], output_path: str = None) -> str:
        """
        Generate CSV with additional summary statistics
        
        Args:
            report_data: List of dictionaries containing store metrics
            output_path: Optional custom output path
            
        Returns:
            str: Path to the generated CSV file
        """
        
        csv_path = CSVGenerator.generate_store_report_csv(report_data, output_path)
        
        summary_path = csv_path.replace('.csv', '_summary.csv')
        
        try:
            total_stores = len(report_data)
            
            metrics = ['uptime_last_hour', 'uptime_last_day', 'uptime_last_week',
                      'downtime_last_hour', 'downtime_last_day', 'downtime_last_week']
            
            summary_stats = {'metric': [], 'average': [], 'total_stores': []}
            
            for metric in metrics:
                values = [row.get(metric, 0) for row in report_data if row.get(metric, 0) > 0]
                avg = sum(values) / len(values) if values else 0
                
                summary_stats['metric'].append(metric)
                summary_stats['average'].append(round(avg, 2))
                summary_stats['total_stores'].append(len(values))
            
            summary_stats['metric'].append('total_stores_processed')
            summary_stats['average'].append(total_stores)
            summary_stats['total_stores'].append(total_stores)
            
            with open(summary_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=['metric', 'average', 'stores_with_data'])
                writer.writeheader()
                
                for i in range(len(summary_stats['metric'])):
                    writer.writerow({
                        'metric': summary_stats['metric'][i],
                        'average': summary_stats['average'][i], 
                        'stores_with_data': summary_stats['total_stores'][i]
                    })
            
            logger.info(f"Summary report generated: {summary_path}")
            
        except Exception as e:
            logger.warning(f"Could not generate summary report: {str(e)}")
        
        return csv_path
    
    @staticmethod
    def get_file_info(file_path: str) -> Dict:
        """
        Get information about the generated CSV file
        
        Args:
            file_path: Path to the CSV file
            
        Returns:
            Dict: File information
        """
        try:
            if not os.path.exists(file_path):
                return {"error": "File does not exist"}
            
            file_stats = os.stat(file_path)
            
            with open(file_path, 'r', encoding='utf-8') as f:
                row_count = sum(1 for line in f) - 1 
            
            return {
                "file_path": file_path,
                "file_size_bytes": file_stats.st_size,
                "file_size_mb": round(file_stats.st_size / (1024 * 1024), 2),
                "row_count": row_count,
                "created_timestamp": datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
                "modified_timestamp": datetime.fromtimestamp(file_stats.st_mtime).isoformat()
            }
            
        except Exception as e:
            return {"error": f"Could not get file info: {str(e)}"}