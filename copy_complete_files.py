#!/usr/bin/env python3
"""
Script to copy complete files to metalogs_complete directory.
Prioritizes metalogs_updated as the primary source, then falls back to other directories.
"""

import os
import shutil
from pathlib import Path

# Define source directories (in priority order)
source_directories = [
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_updated",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_base2",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/Files-Dados-EA Global_Fernandes",
    "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/metalogs"
]

# Target directory
target_directory = "/home/caraujo/Documents/EA_PYTHON/expert_advisor_python/temp_metalogs/metalogs_complete"

# Complete dates from the report (all 4 file types must be present)
complete_dates = [
    "2025.12.02",
    "2025.12.03",
    "2025.12.09",
    "2025.12.12",
    "2025.12.15"
]

# File types to copy
file_types = [
    "DADOS_RADAR_IBOV",
    "DADOS_DI_QUANT",
    "DADOS_VOLVOL",
    "EA_GLOBAL"
]

def find_file(source_dir, file_type, date):
    """Find a file in the source directory"""
    filename = f"{file_type}_{date}.csv"
    filepath = os.path.join(source_dir, filename)
    if os.path.exists(filepath):
        return filepath
    return None

def copy_complete_files():
    """Copy all complete files to the target directory"""
    # Create target directory if it doesn't exist
    os.makedirs(target_directory, exist_ok=True)
    
    copied_files = []
    missing_files = []
    
    print(f"Copying complete files to: {target_directory}\n")
    
    for date in complete_dates:
        print(f"Processing date: {date}")
        date_complete = True
        date_files = []
        
        for file_type in file_types:
            file_found = False
            
            # Try each source directory in priority order
            for source_dir in source_directories:
                filepath = find_file(source_dir, file_type, date)
                if filepath:
                    # Copy file to target directory
                    target_file = os.path.join(target_directory, f"{file_type}_{date}.csv")
                    shutil.copy2(filepath, target_file)
                    date_files.append(f"{file_type}_{date}.csv")
                    copied_files.append(target_file)
                    print(f"  ✓ Copied {file_type} from {os.path.basename(source_dir)}")
                    file_found = True
                    break
            
            if not file_found:
                print(f"  ✗ Missing {file_type}_{date}.csv")
                missing_files.append(f"{file_type}_{date}.csv")
                date_complete = False
        
        if date_complete:
            print(f"  → Date {date}: All 4 files copied successfully\n")
        else:
            print(f"  → Date {date}: INCOMPLETE - some files missing\n")
    
    # Summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total complete dates: {len(complete_dates)}")
    print(f"Files copied: {len(copied_files)}")
    print(f"Files missing: {len(missing_files)}")
    
    if missing_files:
        print("\nMissing files:")
        for missing in missing_files:
            print(f"  - {missing}")
    else:
        print("\n✓ All complete files successfully copied!")
    
    print(f"\nTarget directory: {target_directory}")

if __name__ == "__main__":
    copy_complete_files()

