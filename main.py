"""
main.py - Main pipeline orchestrator
Runs the complete data validation workflow
"""
import sys
from data_validator import DataValidator
from data_standardizer import DataStandardizer
from report_generator import ReportGenerator
import json

def run_validation_pipeline(csv_path: str, schema_path: str, output_dir: str = './output'):
    """
    Main pipeline to validate and process CSV data
    
    Args:
        csv_path: Path to input CSV file
        schema_path: Path to JSON schema file
        output_dir: Directory for output files
    """
    print("="*60)
    print("DATA VALIDATION PIPELINE")
    print("="*60)
    
    try:
        # Step 1: Initialize validator
        print("\n[1/6] Initializing validator with schema...")
        validator = DataValidator(schema_path)
        print(f"✓ Schema loaded: {validator.schema.get('name', 'Unknown')}")
        
        # Step 2: Load CSV
        print("\n[2/6] Loading CSV data...")
        df = validator.load_csv(csv_path)
        print(f"✓ Loaded {len(df)} records with {len(df.columns)} columns")
        
        # Step 3: Standardize data
        print("\n[3/6] Standardizing data formats...")
        standardizer = DataStandardizer(validator.schema)
        df = standardizer.standardize_all(df)
        df = standardizer.remove_duplicates(df)
        print(f"✓ Data standardized and duplicates removed")
        print(f"  Records after deduplication: {len(df)}")
        
        # Step 4: Validate data
        print("\n[4/6] Validating data against schema...")
        df = validator.validate_dataframe(df)
        stats = validator.get_stats()
        print(f"✓ Validation complete")
        print(f"  Valid records: {stats['valid_records']}")
        print(f"  Invalid records: {stats['invalid_records']}")
        
        # Step 5: Generate reports
        print("\n[5/6] Generating quality reports...")
        reporter = ReportGenerator(stats, df, validator.schema)
        
        html_report = reporter.generate_html_report(f'{output_dir}/data_quality_report.html')
        print(f"✓ HTML report generated: {html_report}")
        
        if stats['invalid_records'] > 0:
            invalid_csv = reporter.export_invalid_records(f'{output_dir}/invalid_records.csv')
            print(f"✓ Invalid records exported: {invalid_csv}")
        
        # Step 6: Save cleaned data
        print("\n[6/6] Saving cleaned data...")
        valid_df = df[df['is_valid'] == True].drop(['is_valid', 'validation_errors'], axis=1)
        valid_df.to_csv(f'{output_dir}/cleaned_data.csv', index=False)
        print(f"✓ Cleaned data saved: {output_dir}/cleaned_data.csv")
        
        # Print summary
        print("\n" + "="*60)
        print("VALIDATION SUMMARY")
        print("="*60)
        print(f"Total Records Processed: {stats['total_records']}")
        print(f"Valid Records: {stats['valid_records']} ({stats['valid_records']/stats['total_records']*100:.1f}%)")
        print(f"Invalid Records: {stats['invalid_records']} ({stats['invalid_records']/stats['total_records']*100:.1f}%)")
        print("\nOutput Files:")
        print(f"  - {output_dir}/data_quality_report.html")
        print(f"  - {output_dir}/cleaned_data.csv")
        if stats['invalid_records'] > 0:
            print(f"  - {output_dir}/invalid_records.csv")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Configuration
    CSV_FILE = "raw_data.csv"
    SCHEMA_FILE = "schema.json"
    OUTPUT_DIR = "./output"
    
    # Create output directory
    import os
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Run pipeline
    success = run_validation_pipeline(CSV_FILE, SCHEMA_FILE, OUTPUT_DIR)
    
    sys.exit(0 if success else 1)