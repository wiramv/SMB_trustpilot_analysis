import pandas as pd
import glob

files = glob.glob("*.csv")

dfs = [pd.read_csv(file) for file in files]
merged_df = pd.concat(dfs, ignore_index=True)
merged_df.to_csv("trustpilot_reviews_full.csv", index=False)