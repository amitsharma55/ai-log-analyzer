#!/usr/bin/env python3
"""
Create a test-sized sample from the minimal log file.
This ensures we can test with all fields but fewer passengers.
"""

import json
import sys


def create_test_sample(input_file="archive/log_minimal.json", output_file="log_data/log_test.json", num_passengers=100):
    """Extract a subset of passengers from minimal log."""
    
    print(f"📖 Reading {input_file}...")
    
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {input_file} not found")
        print("   Run: python3 create_minimal_log.py first")
        sys.exit(1)
    
    original_count = len(data.get("passengers", []))
    print(f"   Original passengers: {original_count}")
    
    # Keep metadata but reduce passengers
    data["passengers"] = data["passengers"][:num_passengers]
    
    # Update metadata
    if "system_metadata" in data:
        data["system_metadata"]["total_pax_records"] = num_passengers
        data["system_metadata"]["notes"] = data["system_metadata"].get("notes", [])
        data["system_metadata"]["notes"].append(
            f"Test sample: {num_passengers} of {original_count} passengers"
        )
    
    print(f"\n💾 Writing {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    import os
    size_kb = os.path.getsize(output_file) / 1024
    
    print(f"\n✅ Success!")
    print(f"   Passengers: {num_passengers} (from {original_count})")
    print(f"   File size: {size_kb:.1f} KB")
    print(f"\n🚀 Test with:")
    print(f"   python local_test.py")
    print(f"   (already configured to use log_test.json)")


if __name__ == "__main__":
    num_passengers = 100
    
    if len(sys.argv) > 1:
        num_passengers = int(sys.argv[1])
    
    create_test_sample(num_passengers=num_passengers)
