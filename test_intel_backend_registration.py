#!/usr/bin/env python3
"""
Test Intel backend registration and structure
"""
import sys
import os
import re
from pathlib import Path

def test_backend_structure():
    """Test that Intel backend has correct structure"""
    print("=" * 70)
    print("Testing Intel Backend Structure")
    print("=" * 70)
    print()
    
    base_dir = Path(__file__).parent
    intel_backend = base_dir / "3rdparty" / "triton" / "third_party" / "intel" / "backend"
    
    results = []
    
    # Check files exist
    print("1. Checking backend files...")
    required_files = ["compiler.py", "driver.py", "__init__.py"]
    for file in required_files:
        path = intel_backend / file
        exists = path.exists()
        results.append(exists)
        status = "✅" if exists else "❌"
        print(f"   {status} {file}: {'exists' if exists else 'missing'}")
    
    # Check compiler.py structure
    print("\n2. Checking compiler.py structure...")
    compiler_path = intel_backend / "compiler.py"
    if compiler_path.exists():
        content = compiler_path.read_text()
        
        checks = [
            ("Imports BaseBackend", "BaseBackend" in content),
            ("Has backend class", bool(re.search(r'class\s+\w+.*BaseBackend', content))),
            ("Imports GPUTarget", "GPUTarget" in content),
        ]
        
        for name, check in checks:
            results.append(check)
            status = "✅" if check else "❌"
            print(f"   {status} {name}")
        
        # Extract class name
        match = re.search(r'class\s+(\w+).*BaseBackend', content)
        if match:
            print(f"   ✅ Backend class name: {match.group(1)}")
    
    # Check driver.py structure
    print("\n3. Checking driver.py structure...")
    driver_path = intel_backend / "driver.py"
    if driver_path.exists():
        content = driver_path.read_text()
        
        checks = [
            ("Imports DriverBase", "DriverBase" in content),
            ("Has driver class", bool(re.search(r'class\s+\w+.*DriverBase', content))),
        ]
        
        for name, check in checks:
            results.append(check)
            status = "✅" if check else "❌"
            print(f"   {status} {name}")
        
        # Extract class name
        match = re.search(r'class\s+(\w+).*DriverBase', content)
        if match:
            print(f"   ✅ Driver class name: {match.group(1)}")
    
    # Check setup.py registration
    print("\n4. Checking setup.py registration...")
    setup_path = base_dir / "python" / "setup.py"
    if setup_path.exists():
        content = setup_path.read_text()
        
        checks = [
            ("Intel in BackendInstaller.copy", '"intel"' in content or "'intel'" in content),
            ("Intel in entry_points", 'intel' in content and 'triton.backends' in content),
        ]
        
        for name, check in checks:
            results.append(check)
            status = "✅" if check else "❌"
            print(f"   {status} {name}")
    
    # Summary
    print("\n" + "=" * 70)
    passed = sum(results)
    total = len(results)
    print(f"Summary: {passed}/{total} checks passed")
    
    if passed == total:
        print("✅ All backend structure checks passed!")
        print("\nNote: Full Python module needs to be built for runtime testing.")
        return 0
    else:
        print(f"⚠️  {total - passed} check(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(test_backend_structure())
