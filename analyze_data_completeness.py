#!/usr/bin/env python3
"""
Script to analyze data completeness across three directories.
Checks if files contain data from at least 9 AM to 18 PM (6 PM).
"""

import os
import csv
from datetime import datetime
from collections import defaultdict
import re

# Define directories to analyze
directories = [
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_base2",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/Files-Dados-EA Global_Fernandes",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_updated",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/dados_antigos",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/metalogs"
]

# File prefixes to analyze
file_prefixes = [
    "DADOS_RADAR_IBOV",
    "DADOS_DI_QUANT",
    "DADOS_VOLVOL",
    "EA_GLOBAL"
]

def extract_date_from_filename(filename):
    """Extract date from filename like DADOS_RADAR_IBOV_2025.12.11.csv"""
    match = re.search(r'(\d{4}\.\d{2}\.\d{2})', filename)
    if match:
        return match.group(1)
    return None

def parse_datetime(datetime_str):
    """Parse datetime string in format 'YYYY.MM.DD HH:MM:SS'"""
    try:
        return datetime.strptime(datetime_str, '%Y.%m.%d %H:%M:%S')
    except:
        return None

def check_time_range(filepath):
    """Check if file has data from at least 9 AM to 18 PM"""
    try:
        first_time = None
        last_time = None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            
            # Check if DataHora column exists
            if 'DataHora' not in reader.fieldnames:
                return None, None, False
            
            # Read all timestamps
            timestamps = []
            for row in reader:
                if 'DataHora' in row and row['DataHora']:
                    dt = parse_datetime(row['DataHora'])
                    if dt:
                        timestamps.append(dt)
            
            if not timestamps:
                return None, None, False
            
            first_time = min(timestamps)
            last_time = max(timestamps)
            
            # Extract time components
            first_hour = first_time.hour
            first_minute = first_time.minute
            last_hour = last_time.hour
            last_minute = last_time.minute
            
            # Check if data ranges from at least 9 AM to 18 PM
            # We consider data complete if:
            # - Starts at or before 9:30 AM (to account for market opening delays)
            # - Ends at or after 18:00 PM (6 PM)
            first_time_minutes = first_hour * 60 + first_minute
            last_time_minutes = last_hour * 60 + last_minute
            
            # 9:30 AM = 9*60 + 30 = 570 minutes
            # 18:00 PM = 18*60 = 1080 minutes
            has_9am = first_time_minutes <= 570  # 9:30 AM or earlier
            has_18pm = last_time_minutes >= 1080  # 18:00 PM or later
            
            is_complete = has_9am and has_18pm
            
            return first_time, last_time, is_complete
        
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return None, None, False

def analyze_directory(directory_path):
    """Analyze all CSV files in a directory"""
    results = defaultdict(lambda: defaultdict(dict))
    
    if not os.path.exists(directory_path):
        print(f"Directory not found: {directory_path}")
        return results
    
    # Get all CSV files
    csv_files = [f for f in os.listdir(directory_path) if f.endswith('.csv')]
    
    for filename in csv_files:
        # Check if file matches any of our prefixes
        matches_prefix = any(filename.startswith(prefix) for prefix in file_prefixes)
        if not matches_prefix:
            continue
        
        # Extract date and file type
        date = extract_date_from_filename(filename)
        if not date:
            continue
        
        # Determine file type
        file_type = None
        for prefix in file_prefixes:
            if filename.startswith(prefix):
                file_type = prefix
                break
        
        if not file_type:
            continue
        
        # Check time range
        filepath = os.path.join(directory_path, filename)
        first_time, last_time, is_complete = check_time_range(filepath)
        
        results[date][file_type] = {
            'filename': filename,
            'first_time': first_time,
            'last_time': last_time,
            'is_complete': is_complete
        }
    
    return results

def main():
    """Main analysis function"""
    all_results = {}
    
    # Analyze each directory
    for directory in directories:
        dir_name = os.path.basename(directory)
        print(f"Analyzing directory: {dir_name}")
        results = analyze_directory(directory)
        all_results[dir_name] = results
        print(f"  Found {len(results)} unique dates")
    
    # Generate markdown report
    markdown_content = generate_markdown_report(all_results)
    
    # Write markdown file
    output_path = "/home/caraujo/Documents/EA_PYTHON/data_completeness_report.md"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    print(f"\nReport generated: {output_path}")

def generate_markdown_report(all_results):
    """Generate markdown report"""
    md = []
    md.append("# Data Completeness Report")
    md.append("")
    md.append("This report analyzes data completeness across multiple directories.")
    md.append("")
    md.append("**Completeness Criteria:**")
    md.append("A day is considered **complete** if:")
    md.append("- All 4 file types are present (DADOS_RADAR_IBOV, DADOS_DI_QUANT, DADOS_VOLVOL, EA_GLOBAL)")
    md.append("- Each file contains data starting at or before **9:30 AM** (to account for market opening delays)")
    md.append("- Each file contains data ending at or after **18:00 PM (6 PM)**")
    md.append("")
    md.append("This ensures the database will have complete trading day coverage from market open to close.")
    md.append("")
    md.append("## Summary")
    md.append("")
    
    # Calculate summary statistics
    total_days = set()
    complete_days_by_dir = defaultdict(set)
    complete_days_all_files = set()
    
    for dir_name, results in all_results.items():
        for date, file_types in results.items():
            total_days.add(date)
            # Check if all required file types exist and are complete
            all_complete = True
            # Must have all 4 file types (check that all prefixes are present)
            for prefix in file_prefixes:
                if prefix not in file_types:
                    all_complete = False
                    break
            # If all types exist, check if they're all complete
            if all_complete:
                for file_type, info in file_types.items():
                    if file_type in file_prefixes and not info['is_complete']:
                        all_complete = False
                        break
            if all_complete:
                complete_days_by_dir[dir_name].add(date)
                complete_days_all_files.add(date)
    
    md.append(f"- **Total unique dates found**: {len(total_days)}")
    md.append(f"- **Dates with complete data (all file types)**: {len(complete_days_all_files)}")
    md.append("")
    
    for dir_name in all_results.keys():
        md.append(f"- **{dir_name}**: {len(complete_days_by_dir[dir_name])} complete days")
    
    md.append("")
    md.append("---")
    md.append("")
    
    # Detailed analysis by directory
    for dir_name, results in all_results.items():
        md.append(f"## Directory: `{dir_name}`")
        md.append("")
        
        # Group by date
        dates = sorted(results.keys())
        
        # Create table for complete days
        md.append("### Complete Days (9 AM - 18 PM)")
        md.append("")
        md.append("| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |")
        md.append("|------|------------------|-----------------|--------------|-----------|--------|")
        
        complete_dates = []
        incomplete_dates = []
        
        for date in dates:
            file_types = results[date]
            row = [date]
            
            all_complete = True
            for prefix in file_prefixes:
                if prefix in file_types:
                    info = file_types[prefix]
                    if info['is_complete']:
                        first_str = info['first_time'].strftime('%H:%M') if info['first_time'] else 'N/A'
                        last_str = info['last_time'].strftime('%H:%M') if info['last_time'] else 'N/A'
                        row.append(f"✓ ({first_str}-{last_str})")
                    else:
                        first_str = info['first_time'].strftime('%H:%M') if info['first_time'] else 'N/A'
                        last_str = info['last_time'].strftime('%H:%M') if info['last_time'] else 'N/A'
                        row.append(f"✗ ({first_str}-{last_str})")
                        all_complete = False
                else:
                    row.append("Missing")
                    all_complete = False
            
            status = "✓ Complete" if all_complete else "✗ Incomplete"
            row.append(status)
            
            if all_complete:
                complete_dates.append(row)
            else:
                incomplete_dates.append(row)
        
        # Add complete dates first
        for row in complete_dates:
            md.append("| " + " | ".join(row) + " |")
        
        # Add incomplete dates
        for row in incomplete_dates:
            md.append("| " + " | ".join(row) + " |")
        
        md.append("")
        md.append(f"**Summary for {dir_name}:**")
        md.append(f"- Complete days: {len(complete_dates)}")
        md.append(f"- Incomplete days: {len(incomplete_dates)}")
        md.append("")
        md.append("---")
        md.append("")
    
    # Cross-directory comparison
    md.append("## Cross-Directory Comparison")
    md.append("")
    md.append("### Dates Available in Each Directory")
    md.append("")
    
    all_dates = set()
    for results in all_results.values():
        all_dates.update(results.keys())
    
    # Create dynamic table header
    dir_names = list(all_results.keys())
    header = "| Date | " + " | ".join(dir_names) + " |"
    # Create separator with proper markdown table format
    separator_parts = ["------"] + ["---" for _ in dir_names]
    separator = "|" + "|".join(separator_parts) + "|"
    md.append(header)
    md.append(separator)
    
    for date in sorted(all_dates):
        row = [date]
        for dir_name in all_results.keys():
            if date in all_results[dir_name]:
                file_types = all_results[dir_name][date]
                # Check if all required file types exist and are complete
                all_complete = True
                # Must have all 4 file types (check that all prefixes are present)
                for prefix in file_prefixes:
                    if prefix not in file_types:
                        all_complete = False
                        break
                # If all types exist, check if they're all complete
                if all_complete:
                    for file_type, info in file_types.items():
                        if file_type in file_prefixes and not info['is_complete']:
                            all_complete = False
                            break
                if all_complete:
                    row.append("✓ Complete")
                else:
                    row.append("✗ Incomplete")
            else:
                row.append("Not found")
        md.append("| " + " | ".join(row) + " |")
    
    md.append("")
    md.append("### Recommended Data Source")
    md.append("")
    md.append("For building a database with complete data (9 AM - 18 PM), use the following priority:")
    md.append("")
    md.append("1. **First choice**: Use dates marked as '✓ Complete' from any directory")
    md.append("2. **Cross-reference**: Compare complete dates across directories to ensure consistency")
    md.append("3. **Missing data**: For incomplete dates, check if other directories have complete versions")
    md.append("")
    
    return "\n".join(md)

if __name__ == "__main__":
    main()
