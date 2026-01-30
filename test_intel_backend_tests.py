#!/usr/bin/env python3
"""
Check Intel backend test readiness
"""
import sys
import os
from pathlib import Path

def check_test_readiness():
    """Check if Intel backend tests can be run"""
    print("=" * 70)
    print("Intel Backend Test Readiness Check")
    print("=" * 70)
    print()
    
    base_dir = Path(__file__).parent
    test_dir = base_dir / "3rdparty" / "triton" / "third_party" / "intel" / "python" / "test"
    
    results = []
    
    # Check test files exist
    print("1. Checking test files...")
    if test_dir.exists():
        test_files = list(test_dir.glob("test_*.py"))
        results.append(len(test_files) > 0)
        status = "✅" if len(test_files) > 0 else "❌"
        print(f"   {status} Found {len(test_files)} test file(s)")
        for test_file in test_files:
            print(f"      - {test_file.name}")
    else:
        results.append(False)
        print("   ❌ Test directory not found")
    
    # Check dependencies
    print("\n2. Checking dependencies...")
    
    # Check pytest
    try:
        import pytest
        results.append(True)
        print(f"   ✅ pytest {pytest.__version__} installed")
    except ImportError:
        results.append(False)
        print("   ❌ pytest not installed")
    
    # Check torch
    try:
        import torch
        results.append(True)
        print(f"   ✅ PyTorch {torch.__version__} installed")
    except ImportError:
        results.append(False)
        print("   ❌ PyTorch not installed")
    
    # Check triton (this will likely fail)
    print("\n3. Checking Triton module...")
    sys.path.insert(0, str(base_dir / "python"))
    try:
        import triton
        results.append(True)
        print("   ✅ Triton can be imported")
        try:
            # Try to access backends
            if hasattr(triton, 'backends'):
                backends = triton.backends
                print(f"   ✅ Backends available: {list(backends.keys()) if hasattr(backends, 'keys') else 'N/A'}")
                if 'intel' in str(backends).lower():
                    print("   ✅ Intel backend appears to be registered")
                else:
                    print("   ⚠️  Intel backend not found in backends")
        except Exception as e:
            print(f"   ⚠️  Cannot check backends: {e}")
    except ImportError as e:
        results.append(False)
        print(f"   ❌ Cannot import triton: {e}")
        print("   ⚠️  Triton Python module needs to be built")
    
    # Check if _C.libtriton exists (C++ extension)
    print("\n4. Checking C++ extension...")
    if 'triton' in sys.modules:
        try:
            import triton._C.libtriton
            results.append(True)
            print("   ✅ triton._C.libtriton available (C++ extension built)")
        except (ImportError, AttributeError):
            results.append(False)
            print("   ❌ triton._C.libtriton not available")
            print("   ⚠️  C++ extension needs to be compiled")
    else:
        results.append(False)
        print("   ❌ triton._C.libtriton not available (triton module not imported)")
        print("   ⚠️  C++ extension needs to be compiled")
    
    # Summary
    print("\n" + "=" * 70)
    passed = sum(results)
    total = len(results)
    print(f"Summary: {passed}/{total} checks passed")
    
    if passed == total:
        print("✅ All checks passed - tests should be runnable!")
        return 0
    elif passed >= total - 1:
        print("⚠️  Most checks passed, but some components missing")
        print("\nTo run tests, you need to:")
        if not results[-1]:  # _C.libtriton check
            print("  1. Build Triton Python module: pip install -e python/")
        return 1
    else:
        print("❌ Multiple checks failed - tests cannot run yet")
        return 1

if __name__ == "__main__":
    sys.exit(check_test_readiness())
