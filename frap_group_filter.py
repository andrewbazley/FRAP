import pandas as pd
import numpy as np
import os
from scipy.optimize import curve_fit
from scipy.stats import zscore

# Define exponential plateau function
def single_exponential_plateau(t, YM, Y0, k):
    return YM - (YM - Y0) * np.exp(-k * t)

def analyze_frap(input_path):
    # Load the input CSV file
    data = pd.read_csv(input_path)

    # Create an output directory
    output_dir = os.path.join(os.path.dirname(input_path), "FRAP_analysis_output")
    os.makedirs(output_dir, exist_ok=True)

    # Process each group
    groups = data.groupby('Label')
    all_fits = []
    filtered_fits = []
    average_recovery_data = {}

    for label, group in groups:
        # Identify columns for bleach points (excluding 'Label')
        bleach_columns = [col for col in group.columns if col.startswith("Mean")]
        
        # Remove columns with all NaN values
        valid_bleach_columns = [col for col in bleach_columns if group[col].notna().any()]
        
        # Separate background column (assume last valid Mean column)
        if not valid_bleach_columns:
            continue
        background_col = valid_bleach_columns[-1]
        valid_bleach_columns = valid_bleach_columns[:-1]  # Exclude the background column

        # Remove empty columns from the group data
        group_cleaned = group[['Label'] + valid_bleach_columns].dropna(how='all', axis=1)
        
        # Save the cleaned data for each group to an individual CSV
        group_output_path = os.path.join(output_dir, f"{label}_cleaned_data.csv")
        group_cleaned.to_csv(group_output_path, index=False)
        
        # Prepare storage for fit parameters
        fit_results = []

        for col in valid_bleach_columns:
            intensity = group[col].values

            # Remove NaN or infinite values
            valid_indices = np.isfinite(intensity)
            if not valid_indices.any():  # Skip if no valid data points
                fit_results.append((label, col, np.nan, np.nan, np.nan, 0, None))
                continue

            try:
                # Fit the data to the single exponential plateau
                popt, pcov = curve_fit(single_exponential_plateau, np.arange(len(intensity[valid_indices])), 
                                       intensity[valid_indices], maxfev=5000)
                YM, Y0, k = popt
                
                # Calculate R^2
                residuals = intensity[valid_indices] - single_exponential_plateau(np.arange(len(intensity[valid_indices])) * 30, *popt)
                ss_res = np.sum(residuals**2)
                ss_tot = np.sum((intensity[valid_indices] - np.mean(intensity[valid_indices]))**2)
                r_squared = 1 - (ss_res / ss_tot)
                
                fit_results.append((label, col, YM, Y0, k, r_squared, popt))
            except RuntimeError:
                # If fitting fails, store NaN values
                fit_results.append((label, col, np.nan, np.nan, np.nan, 0, None))

        # Convert fit results to a DataFrame
        fit_df = pd.DataFrame(fit_results, columns=['Label', 'Bleach Point', 'YM', 'Y0', 'k', 'R2', 'Parameters'])

        # Save all fit data for this group
        all_fits.append(fit_df)

        # Filter based on R^2 and outlier k values
        filtered_df = fit_df[(fit_df['R2'] >= 0.4) & (np.abs(zscore(fit_df['k'])) < 2)]
        filtered_fits.append(filtered_df)
        
        # Calculate average recovery curve after filtering
        valid_bleach_points = filtered_df['Bleach Point']
        if not valid_bleach_points.empty:
            valid_columns = group[valid_bleach_points].mean(axis=1)
            average_recovery_data[label] = valid_columns.values

    # Create output CSVs
    all_fits_df = pd.concat(all_fits, ignore_index=True)
    filtered_fits_df = pd.concat(filtered_fits, ignore_index=True)

    # Reorder columns for all fit data
    all_fits_df = all_fits_df[['Label', 'Bleach Point', 'YM', 'Y0', 'k', 'R2', 'Parameters']]

    all_fits_df.to_csv(os.path.join(output_dir, "all_fit_data.csv"), index=False)
    filtered_fits_df.to_csv(os.path.join(output_dir, "filtered_fit_data.csv"), index=False)

    # Save average recovery curve data
    average_recovery_df = pd.DataFrame(average_recovery_data)
    average_recovery_df.to_csv(os.path.join(output_dir, "average_recovery.csv"), index=False)

    print(f"Analysis complete. Results saved in: {output_dir}")

if __name__ == "__main__":
    import argparse

    # Command-line arguments
    parser = argparse.ArgumentParser(description="Analyze FRAP experiment data.")
    parser.add_argument("input_path", type=str, help="Path to the input CSV file.")
    args = parser.parse_args()

    analyze_frap(args.input_path)
