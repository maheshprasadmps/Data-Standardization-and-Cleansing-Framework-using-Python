"""
report_generator.py - Generates HTML/PDF quality reports
"""
import pandas as pd
from datetime import datetime
from typing import Dict, List
import json

class ReportGenerator:
    """Generates data quality reports in HTML/PDF format"""
    
    def __init__(self, stats: Dict, df: pd.DataFrame, schema: Dict):
        """Initialize with validation stats and data"""
        self.stats = stats
        self.df = df
        self.schema = schema
        self.report_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def generate_summary_stats(self) -> str:
        """Generate summary statistics HTML"""
        valid_pct = (self.stats['valid_records'] / self.stats['total_records'] * 100) if self.stats['total_records'] > 0 else 0
        
        html = f"""
        <div class="summary-section">
            <h2>Summary Statistics</h2>
            <table class="stats-table">
                <tr>
                    <td class="label">Total Records:</td>
                    <td class="value">{self.stats['total_records']:,}</td>
                </tr>
                <tr>
                    <td class="label">Valid Records:</td>
                    <td class="value valid">{self.stats['valid_records']:,}</td>
                </tr>
                <tr>
                    <td class="label">Invalid Records:</td>
                    <td class="value invalid">{self.stats['invalid_records']:,}</td>
                </tr>
                <tr>
                    <td class="label">Data Quality Score:</td>
                    <td class="value">{valid_pct:.2f}%</td>
                </tr>
            </table>
        </div>
        """
        return html
    
    def generate_field_analysis(self) -> str:
        """Generate per-field analysis HTML"""
        html = """
        <div class="field-section">
            <h2>Field-Level Analysis</h2>
            <table class="field-table">
                <thead>
                    <tr>
                        <th>Field Name</th>
                        <th>Type</th>
                        <th>Missing %</th>
                        <th>Unique Values</th>
                        <th>Sample Values</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for field in self.schema['fields']:
            field_name = field['name']
            if field_name not in self.df.columns:
                continue
            
            missing_pct = (self.df[field_name].isna().sum() / len(self.df) * 100)
            unique_count = self.df[field_name].nunique()
            sample_values = self.df[field_name].dropna().head(3).tolist()
            sample_str = ', '.join([str(v)[:30] for v in sample_values])
            
            html += f"""
                <tr>
                    <td>{field_name}</td>
                    <td>{field.get('type', 'string')}</td>
                    <td>{missing_pct:.1f}%</td>
                    <td>{unique_count:,}</td>
                    <td class="sample">{sample_str}</td>
                </tr>
            """
        
        html += """
                </tbody>
            </table>
        </div>
        """
        return html
    
    def generate_error_details(self) -> str:
        """Generate error details HTML"""
        html = """
        <div class="error-section">
            <h2>Validation Errors</h2>
        """
        
        if not self.stats['validation_errors']:
            html += "<p class='no-errors'>No validation errors found!</p>"
        else:
            # Show first 100 errors
            errors_to_show = self.stats['validation_errors'][:100]
            html += f"""
            <p>Showing {len(errors_to_show)} of {len(self.stats['validation_errors'])} total errors</p>
            <table class="error-table">
                <thead>
                    <tr>
                        <th>Row</th>
                        <th>Errors</th>
                    </tr>
                </thead>
                <tbody>
            """
            
            for error in errors_to_show:
                error_list = '<br>'.join(error['errors'])
                html += f"""
                    <tr>
                        <td>{error['row']}</td>
                        <td class="error-detail">{error_list}</td>
                    </tr>
                """
            
            html += """
                </tbody>
            </table>
            """
        
        html += "</div>"
        return html
    
    def generate_html_report(self, output_path: str = 'data_quality_report.html'):
        """Generate complete HTML report"""
        
        css = """
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                background-color: white;
                padding: 30px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            h1 {
                color: #2c3e50;
                border-bottom: 3px solid #3498db;
                padding-bottom: 10px;
            }
            h2 {
                color: #34495e;
                margin-top: 30px;
                border-bottom: 2px solid #ecf0f1;
                padding-bottom: 8px;
            }
            .header-info {
                color: #7f8c8d;
                font-size: 14px;
                margin-bottom: 20px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
            }
            th {
                background-color: #3498db;
                color: white;
                padding: 12px;
                text-align: left;
            }
            td {
                padding: 10px;
                border-bottom: 1px solid #ecf0f1;
            }
            tr:hover {
                background-color: #f8f9fa;
            }
            .stats-table {
                width: auto;
                max-width: 500px;
            }
            .label {
                font-weight: bold;
                color: #34495e;
            }
            .value {
                text-align: right;
                font-size: 18px;
            }
            .valid {
                color: #27ae60;
                font-weight: bold;
            }
            .invalid {
                color: #e74c3c;
                font-weight: bold;
            }
            .sample {
                color: #7f8c8d;
                font-size: 12px;
            }
            .error-detail {
                color: #e74c3c;
                font-size: 13px;
            }
            .no-errors {
                color: #27ae60;
                font-size: 16px;
                padding: 20px;
                background-color: #d5f4e6;
                border-radius: 4px;
            }
        </style>
        """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Data Quality Report</title>
            {css}
        </head>
        <body>
            <div class="container">
                <h1>Data Quality Report</h1>
                <div class="header-info">
                    Generated: {self.report_date}
                </div>
                
                {self.generate_summary_stats()}
                {self.generate_field_analysis()}
                {self.generate_error_details()}
            </div>
        </body>
        </html>
        """
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return output_path
    
    def export_invalid_records(self, output_path: str = 'invalid_records.csv'):
        """Export invalid records to CSV"""
        invalid_df = self.df[self.df['is_valid'] == False]
        invalid_df.to_csv(output_path, index=False)
        return output_path