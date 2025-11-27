import pandas as pd
import requests
import time
from datetime import datetime
import urllib.parse
import urllib3
# Configuration
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


API_KEY = 'X47KFIvPV5LB2FKHlVI7zIdaOU3GoUQ9'  # Replace with your actual API key
INPUT_CSV = 'unique_locations.csv'  # Your CSV with lat, longitude columns
OUTPUT_CSV = 'traffic_data_kriss.csv'  # Output file to store all results
INTERVAL_MINUTES = 62  # Run every 62 minutes

def format_coordinates(lat, lon):
    """Format lat/lon to 4 decimal places and create URL-encoded point parameter"""
    lat_formatted = f"{lat:.4f}"
    lon_formatted = f"{lon:.4f}"
    point = f"{lat_formatted}%2C{lon_formatted}"
    return point

def fetch_traffic_data(lat, lon, api_key):
    """Fetch traffic data from TomTom API for a single point"""
    point = format_coordinates(lat, lon)
    url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/14/json?key={api_key}&point={point}"
    
    try:
        response = requests.get(url, timeout=20, verify=False)
        response.raise_for_status()
        data = response.json()
        
        # Extract required fields
        flow_data = data.get('flowSegmentData', {})
        coordinates = flow_data.get('coordinates', {}).get('coordinate', [])
        
        # Create list to store all coordinate records
        records = []
        for coord in coordinates:
            record = {
                'input_latitude': lat,
                'input_longitude': lon,
                'latitude': coord.get('latitude'),
                'longitude': coord.get('longitude'),
                'frc': flow_data.get('frc'),
                'currentSpeed': flow_data.get('currentSpeed'),
                'freeFlowSpeed': flow_data.get('freeFlowSpeed'),
                'currentTravelTime': flow_data.get('currentTravelTime'),
                'freeFlowTravelTime': flow_data.get('freeFlowTravelTime'),
                'confidence': flow_data.get('confidence'),
                'roadClosure': flow_data.get('roadClosure'),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            records.append(record)
        
        return records
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching data for ({lat}, {lon}): {e}")
        return []
    except Exception as e:
        print(f"❌ Unexpected error for ({lat}, {lon}): {e}")
        return []

def process_locations(input_csv, output_csv, api_key):
    """Process all unique locations and fetch traffic data"""
    # Read unique locations
    locations_df = pd.read_csv(input_csv)
    print(f"Loaded {len(locations_df)} locations from {input_csv}")
    # Get unique lat/lon pairs
    unique_locations = locations_df.drop_duplicates(subset=['latitude', 'longitude'])
    
    print(f"\n{'='*60}")
    print(f"Processing {len(unique_locations)} unique locations...")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    
    all_records = []
    success_count = 0
    fail_count = 0
    
    for idx, row in unique_locations.iterrows():
        lat = row['latitude']
        lon = row['longitude']
        
        print(f"[{idx+1}/{len(unique_locations)}] Fetching: ({lat}, {lon})...", end=' ')
        
        records = fetch_traffic_data(lat, lon, api_key)
        
        if records:
            all_records.extend(records)
            success_count += 1
            print(f"✓ Got {len(records)} coordinate points")
        else:
            fail_count += 1
            print(f"✗ Failed (continuing...)")
        
        # Small delay to avoid rate limiting
        time.sleep(0.5)
    
    print(f"\n{'='*60}")
    print(f"Summary: {success_count} succeeded, {fail_count} failed")
    print(f"{'='*60}")
    
    # Convert to DataFrame
    if all_records:
        new_data_df = pd.DataFrame(all_records)
        
        # Append to existing CSV or create new one
        try:
            existing_df = pd.read_csv(output_csv)
            combined_df = pd.concat([existing_df, new_data_df], ignore_index=True)
            combined_df.to_csv(output_csv, index=False)
            print(f"✓ Appended {len(new_data_df)} records to {output_csv}")
            print(f"✓ Total records in file: {len(combined_df)}")
        except FileNotFoundError:
            new_data_df.to_csv(output_csv, index=False)
            print(f"✓ Created new file {output_csv} with {len(new_data_df)} records")
    else:
        print("⚠ No data fetched in this run")

def run_continuous(input_csv, output_csv, api_key, interval_minutes):
    """Run the data collection continuously at specified intervals"""
    print(f"\n{'#'*60}")
    print(f"Starting continuous data collection every {interval_minutes} minutes...")
    print(f"Press Ctrl+C to stop")
    print(f"{'#'*60}")
    
    run_count = 0
    try:
        while True:
            run_count += 1
            print(f"\n\n*** RUN #{run_count} ***")
            
            try:
                process_locations(input_csv, output_csv, api_key)
            except Exception as e:
                print(f"❌ Error in processing: {e}")
                print("Continuing to next scheduled run...")
            
            next_run_time = datetime.now() + pd.Timedelta(minutes=interval_minutes)
            print(f"\n⏰ Waiting {interval_minutes} minutes...")
            print(f"⏰ Next run at: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}")
            time.sleep(interval_minutes * 60)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Stopped by user")
        print(f"Total runs completed: {run_count}")

# Choose one of the following:

# Option 1: Run ONCE only
# print("Running single collection...")
# process_locations(INPUT_CSV, OUTPUT_CSV, API_KEY)

# Option 2: Run CONTINUOUSLY every 62 minutes
# Uncomment the line below to enable continuous mode:
run_continuous(INPUT_CSV, OUTPUT_CSV, API_KEY, INTERVAL_MINUTES)