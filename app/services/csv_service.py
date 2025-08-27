import pandas as pd

def read_csv_content(file_path: str) -> dict:
    df = pd.read_csv(file_path)
    return df.to_dict(orient='records')
