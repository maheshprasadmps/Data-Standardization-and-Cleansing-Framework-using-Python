"""
data_validator.py - Main validation framework module
"""
import pandas as pd
import json
from datetime import datetime
from typing import Dict, List, Tuple
import numpy as np

class DataValidator:
    """Main class for CSV data validation against JSON schema"""
    
    def __init__(self, schema_path: str):
        """Initialize validator with schema file"""
        with open(schema_path, 'r') as f:
            self.schema = json.load(f)
        self.validation_results = []
        self.stats = {
            'total_records': 0,
            'valid_records': 0,
            'invalid_records': 0,
            'validation_errors': []
        }
    
    def load_csv(self, csv_path: str) -> pd.DataFrame:
        """Load CSV file into DataFrame"""
        try:
            df = pd.read_csv(csv_path)
            self.stats['total_records'] = len(df)
            return df
        except Exception as e:
            raise Exception(f"Error loading CSV: {str(e)}")
    
    def validate_schema(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate DataFrame against schema"""
        # Check for required columns
        required_cols = [field['name'] for field in self.schema['fields'] 
                        if field.get('required', False)]
        missing_cols = set(required_cols) - set(df.columns)
        
        if missing_cols:
            raise Exception(f"Missing required columns: {missing_cols}")
        
        # Add validation columns
        df['is_valid'] = True
        df['validation_errors'] = ''
        
        return df
    
    def validate_field(self, value, field_def: Dict) -> Tuple[bool, str]:
        """Validate a single field value against its definition"""
        errors = []
        
        # Check if null/empty
        if pd.isna(value) or value == '':
            if field_def.get('required', False):
                return False, "Required field is empty"
            return True, ""
        
        # Type validation
        field_type = field_def.get('type', 'string')
        
        if field_type == 'integer':
            try:
                int(value)
            except (ValueError, TypeError):
                errors.append(f"Invalid integer value: {value}")
        
        elif field_type == 'float':
            try:
                float(value)
            except (ValueError, TypeError):
                errors.append(f"Invalid float value: {value}")
        
        elif field_type == 'date':
            date_format = field_def.get('format', '%Y-%m-%d')
            try:
                datetime.strptime(str(value), date_format)
            except ValueError:
                errors.append(f"Invalid date format. Expected: {date_format}")
        
        # Range validation for numeric fields
        if field_type in ['integer', 'float'] and not errors:
            try:
                num_value = float(value)
                if 'min' in field_def and num_value < field_def['min']:
                    errors.append(f"Value {num_value} below minimum {field_def['min']}")
                if 'max' in field_def and num_value > field_def['max']:
                    errors.append(f"Value {num_value} above maximum {field_def['max']}")
            except:
                pass
        
        # Pattern validation
        if 'pattern' in field_def:
            import re
            if not re.match(field_def['pattern'], str(value)):
                errors.append(f"Value doesn't match pattern: {field_def['pattern']}")
        
        # Enum validation
        if 'enum' in field_def:
            if value not in field_def['enum']:
                errors.append(f"Value not in allowed list: {field_def['enum']}")
        
        is_valid = len(errors) == 0
        error_msg = "; ".join(errors)
        
        return is_valid, error_msg
    
    def validate_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate all records in DataFrame"""
        df = self.validate_schema(df)
        
        # Create field lookup
        field_lookup = {field['name']: field for field in self.schema['fields']}
        
        # Validate each row
        for idx, row in df.iterrows():
            row_errors = []
            
            for field in self.schema['fields']:
                field_name = field['name']
                if field_name in df.columns:
                    is_valid, error = self.validate_field(row[field_name], field)
                    if not is_valid:
                        row_errors.append(f"{field_name}: {error}")
            
            if row_errors:
                df.at[idx, 'is_valid'] = False
                df.at[idx, 'validation_errors'] = " | ".join(row_errors)
                self.stats['invalid_records'] += 1
                self.stats['validation_errors'].append({
                    'row': idx,
                    'errors': row_errors
                })
            else:
                self.stats['valid_records'] += 1
        
        return df
    
    def get_stats(self) -> Dict:
        """Get validation statistics"""
        return self.stats