#!/usr/bin/env python3
"""
Script to copy files with data from around 10:30 AM until end of day to metalogs_full.
This is for less reliable but still useful data sources.
"""

import os
import csv
import shutil
from datetime import datetime
from collections import defaultdict
import re

# Define source directories (in priority order)
source_directories = [
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_updated",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_base2",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/Files-Dados-EA Global_Fernandes",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/dados_antigos",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/metalogs"
]

# Target directory
target_directory = "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_full"

# File types to process
file_types = [
    "DADOS_RADAR_IBOV",
    "DADOS_DI_QUANT",
    "DADOS_VOLVOL",
    "EA_GLOBAL"
]

def parse_datetime(datetime_str):
    """Parse datetime string in format 'YYYY.MM.DD HH:MM:SS'"""
    try:
        return datetime.strptime(datetime_str, '%Y.%m.%d %H:%M:%S')
    except:
        return None

def check_time_range_full_day(filepath):
    """
    Check if file has data from around 10:30 AM (10:00-11:00) until end of day (18:00+)
    Returns: (first_time, last_time, is_valid)
    """
    try:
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
            first_time_minutes = first_time.hour * 60 + first_time.minute
            last_time_minutes = last_time.hour * 60 + last_time.minute
            
            # Criteria:
            # - Starts between 10:00 AM (600 minutes) and 11:00 AM (660 minutes)
            #   (allowing some flexibility around 10:30)
            # - Ends at or after 18:00 PM (1080 minutes)
            start_ok = 600 <= first_time_minutes <= 660  # 10:00-11:00 AM
            end_ok = last_time_minutes >= 1080  # 18:00 PM or later
            
            is_valid = start_ok and end_ok
            
            return first_time, last_time, is_valid
        
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return None, None, False

def extract_date_from_filename(filename):
    """Extract date from filename like DADOS_RADAR_IBOV_2025.12.11.csv"""
    match = re.search(r'(\d{4}\.\d{2}\.\d{2})', filename)
    if match:
        return match.group(1)
    return None

def find_and_copy_files():
    """Find and copy files that meet the criteria"""
    # Create target directory if it doesn't exist
    os.makedirs(target_directory, exist_ok=True)
    
    # Track files by date to ensure we have all 4 file types
    files_by_date = defaultdict(lambda: defaultdict(dict))
    copied_files = []
    skipped_files = []
    
    print(f"Scanning for files with data from ~10:30 AM to end of day...")
    print(f"Target directory: {target_directory}\n")
    
    # Scan all source directories
    for source_dir in source_directories:
        if not os.path.exists(source_dir):
            continue
        
        dir_name = os.path.basename(source_dir)
        print(f"Scanning: {dir_name}")
        
        csv_files = [f for f in os.listdir(source_dir) if f.endswith('.csv')]
        
        for filename in csv_files:
            # Check if file matches any of our prefixes
            matches_prefix = any(filename.startswith(prefix) for prefix in file_types)
            if not matches_prefix:
                continue
            
            # Extract date and file type
            date = extract_date_from_filename(filename)
            if not date:
                continue
            
            # Determine file type
            file_type = None
            for prefix in file_types:
                if filename.startswith(prefix):
                    file_type = prefix
                    break
            
            if not file_type:
                continue
            
            # Skip if we already have this file from a higher priority directory
            if date in files_by_date and file_type in files_by_date[date]:
                continue
            
            # Check time range
            filepath = os.path.join(source_dir, filename)
            first_time, last_time, is_valid = check_time_range_full_day(filepath)
            
            if is_valid and first_time and last_time:
                files_by_date[date][file_type] = {
                    'source_path': filepath,
                    'filename': filename,
                    'first_time': first_time,
                    'last_time': last_time,
                    'source_dir': dir_name
                }
                print(f"  ✓ Found {file_type}_{date}.csv ({first_time.strftime('%H:%M')}-{last_time.strftime('%H:%M')})")
            else:
                if first_time and last_time:
                    print(f"  ✗ Skipped {file_type}_{date}.csv ({first_time.strftime('%H:%M')}-{last_time.strftime('%H:%M')}) - doesn't meet criteria")
                skipped_files.append(filename)
    
    print("\n" + "=" * 60)
    print("Copying files...")
    print("=" * 60 + "\n")
    
    # Copy files, grouping by date
    dates_with_all_files = []
    dates_with_some_files = []
    
    for date in sorted(files_by_date.keys()):
        date_files = files_by_date[date]
        all_four_present = len(date_files) == 4
        
        if all_four_present:
            dates_with_all_files.append(date)
        else:
            dates_with_some_files.append((date, list(date_files.keys())))
        
        # Copy all files for this date
        for file_type, file_info in date_files.items():
            source_path = file_info['source_path']
            target_file = os.path.join(target_directory, file_info['filename'])
            
            # Copy file
            shutil.copy2(source_path, target_file)
            copied_files.append(target_file)
            print(f"Copied: {file_info['filename']} (from {file_info['source_dir']})")
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total dates found: {len(files_by_date)}")
    print(f"Dates with all 4 file types: {len(dates_with_all_files)}")
    print(f"Dates with partial files: {len(dates_with_some_files)}")
    print(f"Total files copied: {len(copied_files)}")
    
    if dates_with_all_files:
        print(f"\n✓ Complete dates (all 4 files):")
        for date in dates_with_all_files:
            print(f"  - {date}")
    
    if dates_with_some_files:
        print(f"\n⚠ Partial dates (missing some files):")
        for date, present_types in dates_with_some_files:
            missing = [ft for ft in file_types if ft not in present_types]
            print(f"  - {date}: Missing {', '.join(missing)}")
    
    print(f"\nTarget directory: {target_directory}")

if __name__ == "__main__":
    find_and_copy_files()

