"""
data_standardizer.py - Standardizes dates, numbers, and formats
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List

class DataStandardizer:
    """Standardizes data formats based on schema definitions"""
    
    def __init__(self, schema: Dict):
        """Initialize with schema"""
        self.schema = schema
    
    def standardize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize date columns to consistent format"""
        date_fields = [field for field in self.schema['fields'] 
                      if field.get('type') == 'date']
        
        for field in date_fields:
            field_name = field['name']
            if field_name not in df.columns:
                continue
            
            input_format = field.get('format', '%Y-%m-%d')
            output_format = field.get('output_format', '%Y-%m-%d')
            
            def convert_date(value):
                if pd.isna(value) or value == '':
                    return value
                try:
                    # Try parsing with specified format
                    dt = datetime.strptime(str(value), input_format)
                    return dt.strftime(output_format)
                except:
                    # Try pandas date parser as fallback
                    try:
                        dt = pd.to_datetime(value)
                        return dt.strftime(output_format)
                    except:
                        return value  # Return original if can't parse
            
            df[field_name] = df[field_name].apply(convert_date)
        
        return df
    
    def standardize_numbers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize numeric columns"""
        numeric_fields = [field for field in self.schema['fields'] 
                         if field.get('type') in ['integer', 'float']]
        
        for field in numeric_fields:
            field_name = field['name']
            if field_name not in df.columns:
                continue
            
            field_type = field['type']
            
            def convert_number(value):
                if pd.isna(value) or value == '':
                    return value
                try:
                    # Remove common formatting characters
                    clean_value = str(value).replace(',', '').replace('$', '').strip()
                    
                    if field_type == 'integer':
                        return int(float(clean_value))
                    else:
                        num = float(clean_value)
                        # Apply precision if specified
                        if 'precision' in field:
                            return round(num, field['precision'])
                        return num
                except:
                    return value  # Return original if can't convert
            
            df[field_name] = df[field_name].apply(convert_number)
        
        return df
    
    def standardize_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize string columns"""
        string_fields = [field for field in self.schema['fields'] 
                        if field.get('type') == 'string']
        
        for field in string_fields:
            field_name = field['name']
            if field_name not in df.columns:
                continue
            
            transform = field.get('transform', None)
            
            def convert_string(value):
                if pd.isna(value) or value == '':
                    return value
                
                str_value = str(value).strip()
                
                if transform == 'uppercase':
                    return str_value.upper()
                elif transform == 'lowercase':
                    return str_value.lower()
                elif transform == 'title':
                    return str_value.title()
                
                return str_value
            
            df[field_name] = df[field_name].apply(convert_string)
        
        return df
    
    def standardize_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply all standardization rules"""
        df = self.standardize_dates(df)
        df = self.standardize_numbers(df)
        df = self.standardize_strings(df)
        return df
    
    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate records if specified in schema"""
        if self.schema.get('remove_duplicates', False):
            unique_keys = self.schema.get('unique_keys', [])
            if unique_keys:
                df = df.drop_duplicates(subset=unique_keys, keep='first')
            else:
                df = df.drop_duplicates()
        
        return df