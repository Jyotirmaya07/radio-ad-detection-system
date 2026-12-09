import os
import json
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

from app.services import dataset_service

def main():
    print("==================================================")
    print("  MODEL TRAINING & HELD-OUT EVALUATION TEST      ")
    print("==================================================")

    results = dataset_service.train_and_evaluate_model_no_leakage()
    
    print("\n1. DATASET SOURCE FILE SPLIT (NO DATA LEAKAGE):")
    print(f"   Total Audio Files: {results['dataset_summary']['total_audio_files']}")
    print(f"   Train Source Files: {results['dataset_summary']['train_source_files']}")
    print(f"   Test Source Files:  {results['dataset_summary']['test_source_files']}")
    print(f"   Total Feature Windows: {results['dataset_summary']['total_windows']} (Train: {results['dataset_summary']['train_windows_count']}, Test: {results['dataset_summary']['test_windows_count']})")

    metrics = results['held_out_test_metrics']
    print(f"\n2. HELD-OUT TEST PERFORMANCE (Zero Data Leakage):")
    print(f"   Overall Accuracy: {metrics['overall_accuracy']}%")
    print(f"   Test Samples per Class: {metrics['test_sample_counts']}")

    print("\n3. PER-CLASS METRICS:")
    for cls_name, p_metrics in metrics['per_class'].items():
        print(f"   - {cls_name:15s} | Precision: {p_metrics['precision']}% | Recall: {p_metrics['recall']}% | F1-Score: {p_metrics['f1_score']}%")

    print("\n4. CONFUSION MATRIX (Rows: Actual, Cols: Predicted [Music, Advertisement, Jingle]):")
    cm = metrics['confusion_matrix']
    print(f"   Labels: {cm['labels']}")
    for i, row in enumerate(cm['matrix']):
        print(f"   Actual {cm['labels'][i]:15s} -> {row}")

if __name__ == "__main__":
    main()
