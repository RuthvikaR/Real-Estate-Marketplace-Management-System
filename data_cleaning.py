#___Dataset basic cleaning___#

import pandas as pd
import numpy as np
import os
import re
import ast

# Load datasets
df1 = pd.read_csv("Datasets/realestate_dataset/hyderabad.csv", low_memory=False)
df2 = pd.read_csv("Datasets/realestate_dataset/kolkata.csv", low_memory=False)
df3 = pd.read_csv("Datasets/realestate_dataset/mumbai.csv", low_memory=False)
df4 = pd.read_csv("Datasets/realestate_dataset/gurgaon.csv", low_memory=False)

datasets = {
    'Properties_Hyderabad': df1,
    'Properties_Kolkata': df2,
    'Properties_Mumbai': df3,
    'Properties_Gurgaon': df4
}

# Find common headers
headers_list = [set(df.columns) for df in datasets.values()]
common_headers = set.intersection(*headers_list)

print("Common Headers Across All Datasets:")
print(list(common_headers))

# Define headers to remove
headers_to_remove = ['DESCRIPTION', 'PROP_HEADING', 'PROP_ID', 'SOCIETY_NAME', 'BUILDING_NAME', 'TRANSACT_TYPE', 'FACING', 'FORMATTED_LANDMARK_DETAILS', 'TOTAL_LANDMARK_COUNT', 'PREFERENCE', 'PRICE_PER_UNIT_AREA']

# Final list of headers to keep
final_headers = [col for col in common_headers if col not in headers_to_remove]

# Output directory
output_dir = "Datasets/Cleaned Datasets"
os.makedirs(output_dir, exist_ok=True)

# --- Function to assign BATHROOM_NUM based on BEDROOM_NUM ---
def assign_bathroom_num(bedroom_num):
    try:
        bedroom_num = int(bedroom_num)
        if bedroom_num == 1:
            return np.random.choice([1, 2])
        elif bedroom_num == 2:
            return np.random.choice([1, 2, 3])
        elif bedroom_num >= 3:
            return np.random.choice([2, 3])
        else:
            return np.nan
    except:
        return np.nan



# --- Process, clean, impute, and save each dataset ---
for name, df in datasets.items():
    cleaned_df = df[list(final_headers)].copy()

    # Add BATHROOM_NUM
    if 'BEDROOM_NUM' in cleaned_df.columns:
        cleaned_df['BATHROOM_NUM'] = cleaned_df['BEDROOM_NUM'].apply(assign_bathroom_num)
    else:
        print(f"'BEDROOM_NUM' column not found in {name}")


    # Function to extract LOCALITY_NAME from the location column
    def extract_locality(location_str):
        try:
            loc_dict = ast.literal_eval(location_str)
            return loc_dict.get('LOCALITY_NAME', None)
        except (ValueError, SyntaxError):
            return None

    # Extract LOCALITY_NAME if 'location' is present
    if 'location' in df.columns:
        cleaned_df['location'] = cleaned_df['location'].apply(extract_locality)

    # --- Function to convert price string to numeric (in lakhs) ---
    def convert_price_range(price_str):
        try:
            price_str = str(price_str).strip().upper().replace(",", "")

            # Match all price parts and optional units
            matches = re.findall(r'([\d.]+)\s*(CR|L)?', price_str)

            def to_lakhs(value, unit):
                value = float(value)
                if unit == 'CR':
                    return value * 100
                elif unit == 'L':
                    return value
                elif value >= 1000:
                    return value / 100000
                else:
                    return value

            if len(matches) == 1:
                val, unit = matches[0]
                return to_lakhs(val, unit), to_lakhs(val, unit)

            elif len(matches) == 2:
                (val1, unit1), (val2, unit2) = matches

                # Infer unit for val1 from val2 if missing
                if not unit1 and unit2:
                    unit1 = unit2
                elif unit1 and not unit2:
                    unit2 = unit1

                return to_lakhs(val1, unit1), to_lakhs(val2, unit2)

            else:
                return np.nan, np.nan

        except:
            return np.nan, np.nan


    def convert_area_range(area_str):
        try:
            # Convert to string and normalize
            area_str = str(area_str).lower().strip().replace(",", "")

            # Remove known area units
            area_str = re.sub(r'(sq\s*\.?\s*ft\.?)', '', area_str)

            # Remove any extra text (e.g., "carpet", "built up", etc.)
            area_str = re.sub(r'[^\d\-.–]', '', area_str)

            # Normalize en-dash to hyphen
            area_str = area_str.replace("–", "-")

            # Process hyphen-separated range
            if '-' in area_str:
                parts = area_str.split('-')
                if len(parts) == 2:
                    min_area = float(parts[0])
                    max_area = float(parts[1])
                    return min_area, max_area
            elif area_str:
                val = float(area_str)
                return val, val
        except:
            pass
        return np.nan, np.nan



    def clean_secondary_tags(val):
        try:
            # Only try parsing if it looks like a list
            if isinstance(val, str) and val.strip().startswith(('[', '(')):
                val = ast.literal_eval(val)

            if isinstance(val, (list, tuple)):
                return ", ".join(str(v).strip() for v in val if v)

            elif isinstance(val, str):
                return val.strip()

            return np.nan
        except Exception as e:
            return val if isinstance(val, str) else np.nan


    # --- PRICE column --- #
    if 'PRICE' in cleaned_df.columns:
        min_prices = []
        max_prices = []

        for price in cleaned_df['PRICE'].astype(str):
            min_val, max_val = convert_price_range(price)
            min_prices.append(min_val)
            max_prices.append(max_val)

        cleaned_df['MIN_PRICE_LAKH'] = min_prices
        cleaned_df['MAX_PRICE_LAKH'] = max_prices
        cleaned_df.drop(columns=['PRICE'], inplace=True)

    # --- Convert AREA column ---
    if 'AREA' in cleaned_df.columns:
        min_areas = []
        max_areas = []

        for area in cleaned_df['AREA']:
            min_val, max_val = convert_area_range(area)
            min_areas.append(min_val)
            max_areas.append(max_val)

        cleaned_df['MIN_AREA_SQFT'] = min_areas
        cleaned_df['MAX_AREA_SQFT'] = max_areas
        cleaned_df.drop(columns=['AREA'], inplace=True)


    # --- Clean SECONDARY_TAGS column ---
    if 'SECONDARY_TAGS' in cleaned_df.columns:
        cleaned_df['SECONDARY_TAGS'] = cleaned_df['SECONDARY_TAGS'].apply(clean_secondary_tags)


    # --- Function to impute missing values ---
    def impute_missing_values(df, strategy='median'):

        # Special handling for 'SECONDARY_TAGS' column
        if 'SECONDARY_TAGS' in df.columns:
            mode_val = df['SECONDARY_TAGS'].mode()[0] if not df['SECONDARY_TAGS'].mode().empty else 'unknown'
            df['SECONDARY_TAGS'] = df['SECONDARY_TAGS'].fillna(mode_val)

        # Impute numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if df[col].isnull().any():
                if strategy == 'mean':
                    value = df[col].mean()
                elif strategy == 'median':
                    value = df[col].median()
                elif strategy == 'mode':
                    value = df[col].mode()[0] if not df[col].mode().empty else np.nan
                else:
                    raise ValueError("Strategy must be 'mean', 'median', or 'mode'")
                df[col] = df[col].fillna(value)

        # Impute categorical columns
        categorical_cols = df.select_dtypes(include=['object']).columns
        for col in categorical_cols:
            if df[col].isnull().any():
                mode_val = df[col].mode()[0] if not df[col].mode().empty else 'Unknown'
                df[col] = df[col].fillna(mode_val)

        return df

    # Impute missing values
    cleaned_df = impute_missing_values(cleaned_df, strategy='median')



    # --- Extract LATITUDE and LONGITUDE from MAP_DETAILS --- #
    if 'MAP_DETAILS' in cleaned_df.columns:
        def extract_lat_lon(map_str):
            try:
                coord_dict = ast.literal_eval(str(map_str))
                lat = float(coord_dict.get('LATITUDE', np.nan))
                lon = float(coord_dict.get('LONGITUDE', np.nan))
                return pd.Series([lat, lon])
            except:
                return pd.Series([np.nan, np.nan])

        cleaned_df[['LATITUDE', 'LONGITUDE']] = cleaned_df['MAP_DETAILS'].apply(extract_lat_lon)
        cleaned_df.drop(columns=['MAP_DETAILS'], inplace=True)

    # --- Add PROPERTY_ID Column with City Prefix ---
    start_ids = {
        'Properties_Hyderabad': 100000,
        'Properties_Gurgaon': 200000,
        'Properties_Kolkata': 300000,
        'Properties_Mumbai': 400000
    }

    start_id = start_ids.get(name, 0)
    cleaned_df.insert(0, 'PROPERTY_ID', cleaned_df.index + 1 + start_id)


    # Save the cleaned dataset
    output_path = os.path.join(output_dir, f"{name}.csv")
    cleaned_df.to_csv(output_path, index=False)
    print(f"Saved cleaned dataset: {output_path}")



