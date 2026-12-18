
import argparse
import os

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from . import config

RESULTS = str(config.RESULTS_DIR)
MIN_ROWS_PER_LABEL = 30
PLUM, GOLD, SAND = "#5b3a6e", "#d9a441", "#c9b8a6"
CONFUSION_CMAP = LinearSegmentedColormap.from_list("nightshift", ["#f4efe8", "#c9a0dc", PLUM])
def scores(y_true, y_pred):
    return {
        "Accuracy": accuracy_score(y_true, y_pred),
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall": recall_score(y_true, y_pred, zero_division=0),
        "F1-score": f1_score(y_true, y_pred, zero_division=0),
    }
def save_confusion(y_true, y_pred, name):
    cm = confusion_matrix(y_true, y_pred)
    plt.figure(figsize=(4.5, 4))
    sns.heatmap(cm, annot=True, fmt="d", cmap=CONFUSION_CMAP, cbar=False,
                xticklabels=["Alert", "Drowsy"], yticklabels=["Alert", "Drowsy"])
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.title("Confusion Matrix: " + name)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "confusion_" + name.replace(" ", "_") + ".png"), dpi=150)
    plt.close()


def train(csv_path, verbose=False):
    if not os.path.exists(csv_path):
        raise ValueError("Data file not found: %s" % csv_path)
    df = pd.read_csv(csv_path).dropna()
    counts = df["label"].value_counts()
    if counts.get(0, 0) < MIN_ROWS_PER_LABEL or counts.get(1, 0) < MIN_ROWS_PER_LABEL:
        raise ValueError("Need at least %d rows of both Alert and Drowsy data (found Alert %d, Drowsy %d)."
                         % (MIN_ROWS_PER_LABEL, counts.get(0, 0), counts.get(1, 0)))

    os.makedirs(RESULTS, exist_ok=True)
    X = df[config.FEATURES]
    y = df["label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y)
    test_df = df.loc[X_test.index]

    models = {
        "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
        "SVM": make_pipeline(StandardScaler(), SVC(kernel="rbf", probability=True, random_state=42)),
    }

    table = []
    best_name, best_model, best_f1 = None, None, -1
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        result = scores(y_test, pred)
        table.append({"Model": name, **result})
        save_confusion(y_test, pred, name)
        if verbose:
            print("\n", name)
            print(classification_report(y_test, pred, target_names=["Alert", "Drowsy"], zero_division=0))
        if result["F1-score"] > best_f1:
            best_name, best_model, best_f1 = name, model, result["F1-score"]

    metrics = pd.DataFrame(table).round(4)
    metrics.to_csv(os.path.join(RESULTS, "metrics.csv"), index=False)
    metrics.set_index("Model").plot(kind="bar", figsize=(7, 4), ylim=(0, 1.05), color=[PLUM, GOLD, SAND, "#8a5a44"])
    plt.title("Random Forest vs SVM")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "model_comparison.png"), dpi=150)
    plt.close()

    importance = pd.Series(models["Random Forest"].feature_importances_,
                           index=config.FEATURES).sort_values()
    importance.plot(kind="barh", figsize=(6, 3.5), color=PLUM)
    plt.title("Feature Importance (Random Forest)")
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "feature_importance.png"), dpi=150)
    plt.close()

    fixed_pred = (test_df["ear"] < config.FIXED_EAR_THRESHOLD).astype(int)
    personal_pred = (test_df["ear_ratio"] < config.EAR_RATIO_THRESHOLD).astype(int)
    compare = pd.DataFrame([
        {"Method": "Fixed threshold (EAR < 0.25)", **scores(test_df["label"], fixed_pred)},
        {"Method": "Personalized threshold (EAR < 0.75 x baseline)", **scores(test_df["label"], personal_pred)},
    ]).round(4)
    compare.to_csv(os.path.join(RESULTS, "threshold_comparison.csv"), index=False)
    compare.set_index("Method")[["Accuracy", "Precision", "Recall", "F1-score"]].plot(
        kind="bar", figsize=(8, 4.5), ylim=(0, 1.05), color=[PLUM, GOLD, SAND, "#8a5a44"])
    plt.title("Fixed vs Personalized Threshold")
    plt.xticks(rotation=10)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS, "threshold_comparison.png"), dpi=150)
    plt.close()

    config.MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best_model, "name": best_name, "features": config.FEATURES}, str(config.MODEL_FILE))
    return {"metrics": metrics, "compare": compare, "best": best_name, "rows": len(df)}
def main():
    parser = argparse.ArgumentParser(description="Train and evaluate the drowsiness classifiers.")
    parser.add_argument("--csv", default=str(config.DATA_FILE))
    args = parser.parse_args()
    try:
        out = train(args.csv, verbose=True)
    except ValueError as err:
        print(err)
        print("Record data first (dashboard sidebar or scripts/collect_data.py).")
        return
    print("\nRows used:", out["rows"])
    print("Best model:", out["best"], "-> saved as", config.MODEL_FILE)
    print(out["metrics"].to_string(index=False))
    print(out["compare"].to_string(index=False))


if __name__ == "__main__":
    main()
