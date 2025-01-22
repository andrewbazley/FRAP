import pandas as pd
import os
import sys
import numpy as np
import argparse
from scipy.optimize import curve_fit
from sklearn.metrics import r2_score

def exponential_fit(x, a, tau, c):
    """Exponential recovery function."""
    return a * (1 - np.exp(-x / tau)) + c

def calculate_r2(y_true, y_pred):
    """Calculate R² value."""
    return r2_score(y_true, y_pred)

def process_frap_data(input_file, output_file):
    """
    Processes FRAP data:
    1. Background subtraction from all columns (last column).
    2. Normalize to pre-bleach frame (first row) for each column.
    3. Divide by photobleaching correction (second-to-last column).
    """
    df = pd.read_csv(input_file)

   # Identify all "Mean" columns dynamically
    mean_columns = [col for col in df.columns if "Mean" in col]
    background_col = mean_columns[-1]
    photobleaching_col = mean_columns[-2]
    norm_columns = mean_columns[:-1]
    valid_mean_columns = mean_columns[:-2]  # Exclude last two columns

    # Background subtraction for all columns (including photobleaching)
    for col in norm_columns:
        df[col] = df[col] - df[background_col]

    # Normalize each column to its pre-bleach frame (first value = 1)
    for col in norm_columns:
        df[col] = df[col] / df[col].iloc[0]

    # Divide all columns by the photobleaching column
    for col in valid_mean_columns:
        df[col] = df[col] / df[photobleaching_col]
    # Save processed data without the last two columns
    processed_df = df[valid_mean_columns]
    processed_df.to_csv(output_file, index=False)
    print(f"Processed data saved to: {output_file}")
    return processed_df

def filter_valid_columns(df, r2_threshold=0.2, params_output_file=None, movie_name="unknown"):
    """
    Filters valid columns based on R² value from exponential fitting.
    Returns a DataFrame of valid columns.
    Outputs fitting parameters to a CSV if specified.
    """
    x = np.arange(1, len(df) + 1)  # Row indices starting from 1
    valid_columns = {}
    fit_params = []

    for col in df.columns:
        y = df[col].values
        try:
            popt, _ = curve_fit(
                exponential_fit, x, y, maxfev=10000)
            y_fit = exponential_fit(x, *popt)
            r2 = calculate_r2(y, y_fit)

            if r2 >= r2_threshold:
                valid_columns[col] = y
                fit_params.append([movie_name, col, *popt, r2])
                print(f"Column {col}: R² = {r2:.3f}")
            else:
                print(f"Column {col} discarded (R² = {r2:.3f}).")
        except Exception as e:
            print(f"Fitting failed for column {col}: {e}")

    if params_output_file:
        params_df = pd.DataFrame(fit_params, columns=["Movie", "BleachPoint", "a", "tau", "c", "R2"])
        params_df.to_csv(params_output_file, index=False)
        print(f"Fitting parameters saved to: {params_output_file}")

    return pd.DataFrame(valid_columns)

def stack_all_movies(processed_files, output_file):
    """
    Stacks all bleach point columns vertically into a single CSV.
    Adds a 'label' column to indicate movie names.
    Ensures 'label' is the first column.
    """
    combined_data = []
    for file in processed_files:
        movie_name = os.path.basename(file).replace("_processed.csv", "")
        df = pd.read_csv(file)
        df["label"] = movie_name  # Add label column

        # Reorder columns to make 'label' the first column
        df = df[["label"] + [col for col in df.columns if col != "label"]]
        combined_data.append(df)

    stacked_df = pd.concat(combined_data, ignore_index=True)
    stacked_df.to_csv(output_file, index=False)
    print(f"Stacked data saved to: {output_file}")

def average_valid_columns(filtered_files, output_file):
    """
    Averages all valid bleach point columns row-wise for each movie
    and combines them into a single CSV with a 'label' column.
    Ensures 'label' is the first column.
    """
    combined_data = []

    for file in filtered_files:
        movie_name = os.path.basename(file).replace("_filtered.csv", "")
        df = pd.read_csv(file)
        averaged_curve = df.mean(axis=1)  # Average valid bleach points row-wise
        averaged_df = pd.DataFrame({"label": movie_name, "Average": averaged_curve})
        combined_data.append(averaged_df)

    final_df = pd.concat(combined_data, ignore_index=True)

    # Reorder columns to make 'label' the first column
    final_df = final_df[["label"] + [col for col in final_df.columns if col != "label"]]
    final_df.to_csv(output_file, index=False)
    print(f"Averaged recovery curves saved to: {output_file}")
    
def combine_fit_params(results_folder):
    combined_params = []
    for file in os.listdir(results_folder):
        if file.endswith("_fit_params.csv"):
            df = pd.read_csv(os.path.join(results_folder, file))
            combined_params.append(df)

    if combined_params:
        final_df = pd.concat(combined_params, ignore_index=True)
        final_df.to_csv(os.path.join(results_folder, "combined_fit_params.csv"), index=False)
        print("Combined fit parameters saved to: combined_fit_params.csv")
    else:
        print("No fit parameters to combine.")


def main():
    parser = argparse.ArgumentParser(description="Process FRAP data with optional filtering.")
    parser.add_argument("input_dir", help="Directory containing the input CSV files.")
    parser.add_argument("-nofilter", action="store_true", help="Disable curve fitting and filtering.")
    parser.add_argument("-r", type=float, default=0.2, help="R² threshold for filtering (default: 0.2).")
    args = parser.parse_args()

    input_dir = args.input_dir
    r2_threshold = args.r
    apply_filtering = not args.nofilter

    results_folder = os.path.join(input_dir, "results")
    if not os.path.exists(results_folder):
        os.makedirs(results_folder)

    processed_files = []
    filtered_files = []

    for csv_file in os.listdir(input_dir):
        if csv_file.endswith(".csv"):
            input_file = os.path.join(input_dir, csv_file)
            output_file = os.path.join(results_folder, csv_file.replace(".csv", "_processed.csv"))
            processed_df = process_frap_data(input_file, output_file)

            if apply_filtering:
                params_output_file = os.path.join(results_folder, csv_file.replace(".csv", "_fit_params.csv"))
                filtered_df = filter_valid_columns(processed_df, r2_threshold, params_output_file, csv_file)
                filtered_output_file = os.path.join(results_folder, csv_file.replace(".csv", "_filtered.csv"))
                filtered_df.to_csv(filtered_output_file, index=False)
                filtered_files.append(filtered_output_file)
            processed_files.append(output_file)
            combine_fit_params(results_folder)


    # Stack all movies into one CSV
    stacked_output_file = os.path.join(results_folder, "stacked_data.csv")
    stack_all_movies(processed_files, stacked_output_file)

    # Average valid columns
    averaged_output_file = os.path.join(results_folder, "averaged_data.csv")
    average_valid_columns(filtered_files, averaged_output_file)

if __name__ == "__main__":
    main()

