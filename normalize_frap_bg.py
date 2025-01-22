import pandas as pd
import os
import sys
import numpy as np

def normalize_to_pre_bleach(df, intensity_columns):
    """
    Normalize bleach points to the pre-bleach intensity (first frame).
    """
    df_normalized = df.copy()

    for label, group in df_normalized.groupby('Label'):
        # Extract pre-bleach intensities (first frame for each bleach point)
        pre_bleach_intensities = group.iloc[0][intensity_columns]

        # Normalize all rows in the group to the first frame
        for col in intensity_columns:
            df_normalized.loc[group.index, col] = group[col] / pre_bleach_intensities[col]

    return df_normalized

def background_correct(df_normalized, intensity_columns):
    """
    Apply background correction by dividing each intensity column
    by the last intensity column (background column) dynamically for each group.
    """
    df_corrected = df_normalized.copy()

    for label, group in df_corrected.groupby('Label'):
        # Filter intensity columns to include only those with numerical data in the group
        group_intensity_columns = [
            col for col in intensity_columns if group[col].dropna().apply(lambda x: isinstance(x, (int, float))).any()
        ]

        if not group_intensity_columns:
            raise ValueError(f"No valid intensity columns found for group {label}. Check the data.")

        # Dynamically determine the background column for this group
        background_column = group_intensity_columns[-1]  # Last column in this group's intensity columns
        background_values = group[background_column].values

        # Log background column for debugging
        print(f"Processing group: {label}")
        print(f"Validated intensity columns for this group: {group_intensity_columns}")
        print(f"Background column for this group: {background_column}")

        # Divide each intensity column by the background column
        for col in group_intensity_columns:  # Exclude the background column itself
            df_corrected.loc[group.index, col] = group[col].values / background_values

    return df_corrected


def process_frap(input_csv):
    # Load the data
    df = pd.read_csv(input_csv)

    # Replace all zeros with NaN to avoid invalid calculations
    df.replace(0, np.nan, inplace=True)

    # Extract columns containing intensity data (those that start with "Mean")
    intensity_columns = [col for col in df.columns if col.startswith("Mean")]
    
    # Step 1: Normalize to pre-bleach intensity
    df_normalized = normalize_to_pre_bleach(df, intensity_columns)

    # Save the normalized data
    normalized_csv_path = os.path.join(os.path.dirname(input_csv), 'FRAP_normalized.csv')
    df_normalized.to_csv(normalized_csv_path, index=False)
    print(f"Normalized data saved to {normalized_csv_path}")

    # Step 2: Perform background correction
    print(f"Intensity columns: {intensity_columns}")
    print(f"Sample of background column: {df_normalized[intensity_columns[-1]].dropna().head()}")
    df_corrected = background_correct(df_normalized, intensity_columns)

    # Save the background-corrected data
    corrected_csv_path = os.path.join(os.path.dirname(input_csv), 'FRAP_normalized_background_corrected.csv')
    df_corrected.to_csv(corrected_csv_path, index=False)
    print(f"Background-corrected data saved to {corrected_csv_path}")

if __name__ == "__main__":
    # Check if an argument is provided
    if len(sys.argv) != 2:
        print("Usage: python normalize_frap_bg.py <input_csv>")
        sys.exit(1)
    
    # Get the input file from command-line arguments
    input_file = sys.argv[1]
    
    if not os.path.isfile(input_file):
        print(f"Error: The file {input_file} does not exist.")
        sys.exit(1)
    
    # Call the processing function
    process_frap(input_file)
