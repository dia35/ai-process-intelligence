"""
Environment check script — verifies required packages are installed and importable.
"""

import sys

REQUIRED_PACKAGES = [
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("matplotlib", "matplotlib"),
    ("pm4py", "pm4py"),
    ("openpyxl", "openpyxl"),
    ("jupyter", "jupyter_client"),
]

print("=" * 55)
print("AI Process Intelligence MVP — Environment Check")
print("=" * 55)
print(f"Python version: {sys.version}")
print("-" * 55)

all_ok = True

for display_name, import_name in REQUIRED_PACKAGES:
    try:
        module = __import__(import_name)
        version = getattr(module, "__version__", "version not available")
        print(f"  [OK]  {display_name:<12}  {version}")
    except ImportError as e:
        print(f"  [MISSING]  {display_name:<12}  Import failed: {e}")
        all_ok = False
    except Exception as e:
        print(f"  [ERROR]    {display_name:<12}  Unexpected error: {e}")
        all_ok = False

print("-" * 55)

if all_ok:
    print("Environment check completed successfully.")
else:
    print("Some packages are missing. Install with:")
    print("  pip install pandas numpy matplotlib pm4py openpyxl jupyter")
    sys.exit(1)
