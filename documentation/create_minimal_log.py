#!/usr/bin/env python3
"""
Create a minimal log file containing only essential data for analysis.
This dramatically reduces file size while keeping all necessary information.
"""

import json
import sys
from collections import defaultdict


def extract_essential_data(input_file="log_data/log1.json", output_file="log_data/log_minimal.json"):
    """
    Extract only the fields needed for dashboard analysis:
    - System metadata
    - User consent/preferences
    - Persona
    - Ad events (clicks, skips, impressions)
    """
    
    print(f"📖 Reading {input_file}...")
    
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: {input_file} not found")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON - {e}")
        sys.exit(1)
    
    print(f"   Original passengers: {len(data.get('passengers', []))}")
    
    # Keep system metadata as-is
    minimal_data = {
        "system_metadata": data.get("system_metadata", {})
    }
    
    minimal_passengers = []
    total_fields_before = 0
    total_fields_after = 0
    
    for pax in data.get("passengers", []):
        total_fields_before += count_fields(pax)
        
        # Extract only essential fields
        minimal_pax = {}
        
        # 1. Basic ID
        if "pax_core" in pax:
            minimal_pax["pax_id"] = pax["pax_core"].get("pax_id")
            minimal_pax["do_not_disturb"] = pax["pax_core"].get("do_not_disturb", False)
        
        # 2. Consent data
        if "consent_management" in pax:
            minimal_pax["consent"] = {
                "ads_opt_out": pax["consent_management"].get("ads_opt_out", False),
                "marketing_opt_in": pax["consent_management"].get("marketing_opt_in", False)
            }
        
        # 3. Persona for segmentation
        if "predictive_analytics_output" in pax:
            minimal_pax["persona"] = pax["predictive_analytics_output"].get("persona_niche")
        
        # 4. Ad events - THE CRITICAL DATA
        ad_events = extract_ad_events(pax)
        if ad_events:
            minimal_pax["ad_events"] = ad_events
        
        total_fields_after += count_fields(minimal_pax)
        minimal_passengers.append(minimal_pax)
    
    minimal_data["passengers"] = minimal_passengers
    
    # Write minimal file
    print(f"\n💾 Writing {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(minimal_data, f, indent=2)
    
    # Stats
    import os
    original_size = os.path.getsize(input_file) / 1024 / 1024
    minimal_size = os.path.getsize(output_file) / 1024 / 1024
    reduction = ((original_size - minimal_size) / original_size) * 100
    
    print(f"\n✅ Success!")
    print(f"   Original size: {original_size:.2f} MB")
    print(f"   Minimal size: {minimal_size:.2f} MB")
    print(f"   Size reduction: {reduction:.1f}%")
    print(f"   Field reduction: {total_fields_before:,} → {total_fields_after:,} fields")
    print(f"\n🎯 What's included:")
    print(f"   ✓ System metadata")
    print(f"   ✓ User consent (ads_opt_out, marketing_opt_in)")
    print(f"   ✓ User preferences (do_not_disturb)")
    print(f"   ✓ Persona segmentation")
    print(f"   ✓ Ad events (impressions, clicks, skips by creative)")
    print(f"\n🚀 Test with:")
    print(f"   Edit local_test.py line 115:")
    print(f"   test_files = ['{output_file}']")


def extract_ad_events(pax):
    """
    Extract ad interaction data from ife_high_resolution_stream.ad_events.
    Returns aggregated ad events.
    """
    ad_data = None
    
    # Check ife_high_resolution_stream -> ad_events
    if "ife_high_resolution_stream" in pax:
        ife = pax["ife_high_resolution_stream"]
        if "ad_events" in ife:
            events = ife["ad_events"]
            
            # Structure: {total_impressions: int, clicks: [creative_ids], skips: [creative_ids]}
            ad_data = {
                "impressions": events.get("total_impressions", 0),
                "clicks": events.get("clicks", []),
                "skips": events.get("skips", [])
            }
    
    return ad_data


def count_fields(obj):
    """Recursively count all fields in a nested structure"""
    if isinstance(obj, dict):
        return sum(count_fields(v) for v in obj.values()) + len(obj)
    elif isinstance(obj, list):
        return sum(count_fields(item) for item in obj)
    else:
        return 1


if __name__ == "__main__":
    import os
    
    input_file = "archive/log1.json"
    output_file = "archive/log_minimal.json"
    
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    extract_essential_data(input_file, output_file)
