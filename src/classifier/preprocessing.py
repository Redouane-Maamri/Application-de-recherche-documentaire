"""Validate the training manifest and cache the extracted text.

Kept as a separate step for transparency; ``train`` also validates the data.

Usage:
    python -m src.classifier.preprocessing
"""

from src.classifier.dataset import PROCESSED_FILE, prepare_dataset

if __name__ == "__main__":
    df = prepare_dataset()
    print("\n===== DATASET PREPARATION =====")
    print(f"Documents prepared: {len(df)}")
    print(f"Total extracted characters: {df['character_count'].sum()}")
    print("\n===== CATEGORY DISTRIBUTION =====")
    print(df["category"].value_counts().to_string())
    print(f"\nDataset saved to: {PROCESSED_FILE}")
