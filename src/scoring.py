import pandas as pd
import numpy as np

def calculate_vulnerability_score(df):
    """
    Calculates a 0-100 normalized Vulnerability Score.
    Higher score = Greater educational vulnerability.
    """
    # Fill or scale parameters safely
    res_df = df.copy()
    
    # Normalize components dynamically between 0 and 100
    def scale_col(col, invert=False):
        if col not in res_df.columns:
            return pd.Series(50.0, index=res_df.index) # return neutral default
        c_min = res_df[col].min()
        c_max = res_df[col].max()
        if c_max == c_min:
            return pd.Series(50.0, index=res_df.index)
        scaled = (res_df[col] - c_min) / (c_max - c_min) * 100
        return (100 - scaled) if invert else scaled

    # Components
    exclusion = scale_col('out_of_school_children') # higher out of school = more vulnerability
    learning = scale_col('learning_adjusted_years', invert=True) # lower LAYS = higher vulnerability
    gender = scale_col('gender_gap') # higher gender gap = higher vulnerability
    access = scale_col('pupil_teacher_ratio') # higher PTR = higher vulnerability
    
    # Apply weighted calculation
    res_df['vulnerability_score'] = (
        (0.30 * exclusion.fillna(50.0)) +
        (0.30 * learning.fillna(50.0)) +
        (0.20 * gender.fillna(50.0)) +
        (0.20 * access.fillna(50.0))
    )
    return res_df