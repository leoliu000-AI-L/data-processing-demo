"""
Data Processing Pipeline - Clean messy datasets automatically
Author: Leo
GitHub: https://github.com/leoliu000-AI-L/data-processing-demo
"""

import pandas as pd
import numpy as np
import json
import os
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class CleaningReport:
    """Report of data cleaning operations"""
    original_rows: int
    cleaned_rows: int
    duplicates_removed: int
    nulls_handled: int
    formats_standardized: int
    columns_cleaned: List[str]


class DataProcessor:
    """Professional data cleaning and processing pipeline"""
    
    def __init__(self):
        self.report = CleaningReport(0, 0, 0, 0, 0, [])
        self.df: Optional[pd.DataFrame] = None
    
    def load_data(self, file_path: str) -> pd.DataFrame:
        """Load data from CSV, Excel, or JSON"""
        logger.info(f"Loading data from {file_path}")
        
        if file_path.endswith('.csv'):
            self.df = pd.read_csv(file_path)
        elif file_path.endswith(('.xls', '.xlsx')):
            self.df = pd.read_excel(file_path)
        elif file_path.endswith('.json'):
            self.df = pd.read_json(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")
        
        self.report.original_rows = len(self.df)
        logger.info(f"Loaded {len(self.df)} rows, {len(self.df.columns)} columns")
        return self.df
    
    def generate_sample_data(self, rows: int = 1000) -> pd.DataFrame:
        """Generate messy sample data for demonstration"""
        logger.info(f"Generating {rows} rows of messy sample data")
        
        np.random.seed(42)
        
        # Create messy data with common issues
        data = {
            'Name': [f'Person {i}' if i % 10 != 0 else None for i in range(rows)],
            'Email': [f'user{i}@example.com' if i % 15 != 0 else 'invalid-email' for i in range(rows)],
            'Phone': [f'555-{i:04d}' if i % 20 != 0 else 'N/A' for i in range(rows)],
            'Salary': [f'${50000 + i*100:,}' if i % 5 != 0 else 'TBD' for i in range(rows)],
            'Date': [f'2024-{(i%12)+1:02d}-{(i%28)+1:02d}' if i % 8 != 0 else 'invalid' for i in range(rows)],
            'Department': np.random.choice(['Sales', 'Marketing', 'IT', 'HR', 'Finance'], rows),
            'Status': np.random.choice(['Active', 'Inactive', 'Pending', 'N/A'], rows),
            'Rating': np.random.choice([1, 2, 3, 4, 5, None, 'N/A'], rows)
        }
        
        # Add some duplicates
        df = pd.DataFrame(data)
        duplicates = df.sample(50)
        df = pd.concat([df, duplicates], ignore_index=True)
        
        logger.info(f"Generated messy data with {len(df)} rows")
        return df
    
    def remove_duplicates(self) -> 'DataProcessor':
        """Remove duplicate rows"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        original_count = len(self.df)
        self.df = self.df.drop_duplicates()
        duplicates_removed = original_count - len(self.df)
        self.report.duplicates_removed = duplicates_removed
        
        logger.info(f"Removed {duplicates_removed} duplicate rows")
        return self
    
    def handle_nulls(self, strategy: str = 'smart') -> 'DataProcessor':
        """Handle null/missing values"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        nulls_before = self.df.isnull().sum().sum()
        
        if strategy == 'smart':
            # Smart null handling based on data type
            for col in self.df.columns:
                if self.df[col].dtype == 'object':
                    # For text, fill with 'Unknown' or mode
                    if col in ['Name', 'Department']:
                        self.df[col] = self.df[col].fillna('Unknown')
                    elif col == 'Email':
                        self.df[col] = self.df[col].fillna('no-email@example.com')
                    else:
                        self.df[col] = self.df[col].fillna('Unknown')
                else:
                    # For numbers, fill with median (only if numeric)
                    if pd.api.types.is_numeric_dtype(self.df[col]):
                        self.df[col] = self.df[col].fillna(self.df[col].median())
                    else:
                        self.df[col] = self.df[col].fillna(self.df[col].mode()[0] if not self.df[col].mode().empty else 'Unknown')
        
        nulls_after = self.df.isnull().sum().sum()
        nulls_handled = nulls_before - nulls_after
        self.report.nulls_handled = nulls_handled
        
        logger.info(f"Handled {nulls_handled} null values")
        return self
    
    def standardize_formats(self) -> 'DataProcessor':
        """Standardize data formats"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        formats_fixed = 0
        
        # Clean email addresses
        if 'Email' in self.df.columns:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            invalid_emails = ~self.df['Email'].str.match(email_pattern, na=False)
            self.df.loc[invalid_emails, 'Email'] = 'invalid-email@fixed.com'
            formats_fixed += invalid_emails.sum()
        
        # Clean phone numbers
        if 'Phone' in self.df.columns:
            phone_pattern = r'^\d{3}-\d{4}$'
            invalid_phones = ~self.df['Phone'].str.match(phone_pattern, na=False)
            self.df.loc[invalid_phones, 'Phone'] = '000-0000'
            formats_fixed += invalid_phones.sum()
        
        # Clean salary (remove $ and commas)
        if 'Salary' in self.df.columns:
            def clean_salary(x):
                if pd.isna(x) or x == 'TBD':
                    return np.nan
                # Remove $ and commas, convert to float
                cleaned = re.sub(r'[$,]', '', str(x))
                try:
                    return float(cleaned)
                except:
                    return np.nan
            
            self.df['Salary'] = self.df['Salary'].apply(clean_salary)
            formats_fixed += self.df['Salary'].isna().sum()
        
        # Clean dates
        if 'Date' in self.df.columns:
            self.df['Date'] = pd.to_datetime(self.df['Date'], errors='coerce')
            formats_fixed += self.df['Date'].isna().sum()
        
        # Clean status
        if 'Status' in self.df.columns:
            status_mapping = {
                'active': 'Active',
                'ACTIVE': 'Active',
                'inactive': 'Inactive',
                'INACTIVE': 'Inactive',
                'pending': 'Pending',
                'n/a': 'Unknown',
                'N/A': 'Unknown',
                None: 'Unknown'
            }
            self.df['Status'] = self.df['Status'].str.lower().map(status_mapping).fillna('Unknown')
        
        # Clean rating
        if 'Rating' in self.df.columns:
            def clean_rating(x):
                if pd.isna(x) or str(x).upper() == 'N/A':
                    return np.nan
                try:
                    rating = float(x)
                    return min(max(rating, 1), 5)  # Clamp between 1-5
                except:
                    return np.nan
            
            self.df['Rating'] = self.df['Rating'].apply(clean_rating)
        
        self.report.formats_standardized = formats_fixed
        logger.info(f"Standardized {formats_fixed} data formats")
        return self
    
    def add_calculated_fields(self) -> 'DataProcessor':
        """Add useful calculated columns"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        # Add salary ranges
        if 'Salary' in self.df.columns:
            self.df['Salary_Range'] = pd.cut(
                self.df['Salary'],
                bins=[0, 40000, 60000, 80000, float('inf')],
                labels=['Entry', 'Mid', 'Senior', 'Executive']
            )
        
        # Add email domain
        if 'Email' in self.df.columns:
            self.df['Email_Domain'] = self.df['Email'].apply(
                lambda x: x.split('@')[1] if '@' in str(x) else 'unknown'
            )
        
        logger.info("Added calculated fields")
        return self
    
    def generate_report(self) -> Dict:
        """Generate cleaning report"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        self.report.cleaned_rows = len(self.df)
        self.report.columns_cleaned = list(self.df.columns)
        
        report_dict = {
            'original_rows': self.report.original_rows,
            'cleaned_rows': self.report.cleaned_rows,
            'duplicates_removed': self.report.duplicates_removed,
            'nulls_handled': self.report.nulls_handled,
            'formats_standardized': self.report.formats_standardized,
            'columns_cleaned': self.report.columns_cleaned,
            'memory_usage': f"{self.df.memory_usage(deep=True).sum() / 1024:.1f} KB"
        }
        
        return report_dict
    
    def export_data(self, output_path: str = "cleaned_data.csv") -> str:
        """Export cleaned data"""
        if self.df is None:
            raise ValueError("No data loaded")
        
        if output_path.endswith('.csv'):
            self.df.to_csv(output_path, index=False)
        elif output_path.endswith('.xlsx'):
            self.df.to_excel(output_path, index=False)
        elif output_path.endswith('.json'):
            self.df.to_json(output_path, orient='records', indent=2)
        
        logger.info(f"Exported cleaned data to {output_path}")
        return output_path
    
    def run_full_pipeline(self, input_file: Optional[str] = None, output_file: str = "cleaned_data.csv") -> Dict:
        """Run complete data processing pipeline"""
        print("🔧 Data Processing Pipeline")
        print("-" * 40)
        
        # Load or generate data
        if input_file:
            self.load_data(input_file)
        else:
            self.df = self.generate_sample_data(1000)
        
        # Run pipeline
        (self.remove_duplicates()
         .handle_nulls(strategy='smart')
         .standardize_formats()
         .add_calculated_fields())
        
        # Export results
        self.export_data(output_file)
        
        # Generate report
        report = self.generate_report()
        
        print("\n📊 Cleaning Report:")
        print("=" * 40)
        for key, value in report.items():
            print(f"{key:25}: {value}")
        
        # Show sample of cleaned data
        print("\n🔍 Sample of cleaned data:")
        print(self.df.head().to_string())
        
        return report


def main():
    """Run the data processing demo"""
    processor = DataProcessor()
    
    # Run pipeline with generated data
    report = processor.run_full_pipeline(
        output_file="cleaned_data.csv"
    )
    
    # Also export to Excel for demo
    processor.export_data("cleaned_data.xlsx")
    
    print("\n✅ Pipeline complete!")
    print(f"Output files: cleaned_data.csv, cleaned_data.xlsx")


if __name__ == "__main__":
    main()
