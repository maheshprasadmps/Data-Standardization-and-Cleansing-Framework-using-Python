"""
ge_validator.py - Great Expectations integration module
Advanced validation using Great Expectations library
"""
import pandas as pd
import great_expectations as gx
from great_expectations.core.batch import RuntimeBatchRequest
from typing import Dict, List
import json

class GreatExpectationsValidator:
    """Enhanced validator using Great Expectations"""
    
    def __init__(self, schema: Dict):
        """Initialize GE validator with schema"""
        self.schema = schema
        self.context = gx.get_context()
        self.validation_results = []
    
    def create_expectations_from_schema(self, df: pd.DataFrame) -> gx.core.ExpectationSuite:
        """Create GE expectation suite from JSON schema"""
        
        suite_name = self.schema.get('name', 'default_suite').replace(' ', '_')
        suite = self.context.add_or_update_expectation_suite(expectation_suite_name=suite_name)
        
        # Create a validator
        datasource = self.context.sources.add_pandas("pandas_datasource")
        data_asset = datasource.add_dataframe_asset(name="my_dataframe_asset")
        batch_request = data_asset.build_batch_request(dataframe=df)
        validator = self.context.get_validator(
            batch_request=batch_request,
            expectation_suite_name=suite_name
        )
        
        # Add expectations based on schema fields
        for field in self.schema['fields']:
            field_name = field['name']
            field_type = field.get('type', 'string')
            
            # Column exists expectation
            if field.get('required', False):
                validator.expect_column_to_exist(column=field_name)
            
            # Null value expectations
            if field.get('required', False):
                validator.expect_column_values_to_not_be_null(column=field_name)
            
            # Type expectations
            if field_type == 'integer':
                validator.expect_column_values_to_be_of_type(
                    column=field_name,
                    type_='int64',
                    mostly=0.95  # Allow 5% tolerance
                )
            elif field_type == 'float':
                validator.expect_column_values_to_be_of_type(
                    column=field_name,
                    type_='float64',
                    mostly=0.95
                )
            
            # Range expectations for numeric fields
            if field_type in ['integer', 'float']:
                if 'min' in field:
                    validator.expect_column_values_to_be_between(
                        column=field_name,
                        min_value=field['min'],
                        max_value=field.get('max', None),
                        mostly=0.95
                    )
            
            # Pattern/regex expectations
            if 'pattern' in field:
                validator.expect_column_values_to_match_regex(
                    column=field_name,
                    regex=field['pattern'],
                    mostly=0.95
                )
            
            # Enum/set expectations
            if 'enum' in field:
                validator.expect_column_values_to_be_in_set(
                    column=field_name,
                    value_set=field['enum']
                )
        
        # Save the suite
        validator.save_expectation_suite(discard_failed_expectations=False)
        
        return validator
    
    def validate_dataframe(self, df: pd.DataFrame) -> Dict:
        """
        Validate DataFrame using Great Expectations
        
        Returns:
            Dictionary containing validation results
        """
        print("\nRunning Great Expectations validation...")
        
        # Create expectations from schema
        validator = self.create_expectations_from_schema(df)
        
        # Run validation
        checkpoint_config = {
            "name": "my_checkpoint",
            "validations": [
                {
                    "batch_request": validator.active_batch_request,
                    "expectation_suite_name": validator.expectation_suite_name
                }
            ]
        }
        
        checkpoint = self.context.add_or_update_checkpoint(**checkpoint_config)
        results = checkpoint.run()
        
        # Parse results
        validation_result = results.list_validation_results()[0]
        
        summary = {
            'success': validation_result.success,
            'statistics': validation_result.statistics,
            'evaluated_expectations': validation_result.statistics['evaluated_expectations'],
            'successful_expectations': validation_result.statistics['successful_expectations'],
            'unsuccessful_expectations': validation_result.statistics['unsuccessful_expectations'],
            'success_percent': validation_result.statistics['success_percent'],
            'results': []
        }
        
        # Extract detailed results
        for result in validation_result.results:
            if not result.success:
                summary['results'].append({
                    'expectation_type': result.expectation_config.expectation_type,
                    'column': result.expectation_config.kwargs.get('column', 'N/A'),
                    'success': result.success,
                    'result': result.result
                })
        
        return summary
    
    def generate_ge_report(self, output_path: str = './ge_report'):
        """Generate Great Expectations data docs"""
        try:
            self.context.build_data_docs()
            print(f"✓ Great Expectations data docs generated")
            print(f"  View report: {output_path}/index.html")
        except Exception as e:
            print(f"Warning: Could not generate GE docs: {e}")
    
    def get_profiler_report(self, df: pd.DataFrame) -> Dict:
        """Generate automatic data profiling"""
        
        datasource = self.context.sources.add_pandas("profiler_datasource")
        data_asset = datasource.add_dataframe_asset(name="profiler_asset")
        batch_request = data_asset.build_batch_request(dataframe=df)
        
        # Create profiler
        suite_name = "profiled_suite"
        suite = self.context.add_or_update_expectation_suite(suite_name)
        
        validator = self.context.get_validator(
            batch_request=batch_request,
            expectation_suite_name=suite_name
        )
        
        # Auto-generate expectations
        validator.expect_table_row_count_to_be_between(
            min_value=1,
            max_value=1000000
        )
        
        for column in df.columns:
            validator.expect_column_to_exist(column)
            
            # Add basic stats expectations
            if df[column].dtype in ['int64', 'float64']:
                validator.expect_column_mean_to_be_between(
                    column=column,
                    min_value=df[column].mean() * 0.5,
                    max_value=df[column].mean() * 1.5,
                    mostly=0.9
                )
        
        validator.save_expectation_suite()
        
        return {
            'suite_name': suite_name,
            'expectations_count': len(validator.get_expectation_suite().expectations)
        }