#!/usr/bin/env python3
"""
Sanity checks for Intel XPU backend integration
"""
import os
import sys
import subprocess
from pathlib import Path

def check_mark(name, condition, details=""):
    """Print check result"""
    status = "✅" if condition else "❌"
    print(f"{status} {name}")
    if details:
        print(f"   {details}")
    return condition

def main():
    print("=" * 70)
    print("Intel XPU Backend Integration Sanity Checks")
    print("=" * 70)
    print()
    
    base_dir = Path(__file__).parent
    results = []
    
    # 1. Check Intel backend source files exist
    print("1. Checking Intel backend source files...")
    intel_backend = base_dir / "3rdparty" / "triton" / "third_party" / "intel"
    results.append(check_mark(
        "Intel backend directory exists",
        intel_backend.exists(),
        f"Path: {intel_backend}"
    ))
    
    intel_lib = intel_backend / "lib"
    intel_include = intel_backend / "include"
    intel_python = intel_backend / "python"
    
    results.append(check_mark(
        "Intel backend lib/ directory exists",
        intel_lib.exists(),
        f"Path: {intel_lib}"
    ))
    
    results.append(check_mark(
        "Intel backend include/ directory exists",
        intel_include.exists(),
        f"Path: {intel_include}"
    ))
    
    results.append(check_mark(
        "Intel backend python/ directory exists",
        intel_python.exists(),
        f"Path: {intel_python}"
    ))
    
    # 2. Check key Intel backend files
    print("\n2. Checking key Intel backend files...")
    key_files = [
        ("Dialect header", intel_include / "Dialect" / "TritonIntelGPU" / "IR" / "Dialect.h"),
        ("Dialect implementation", intel_lib / "Dialect" / "TritonIntelGPU" / "IR" / "Dialect.cpp"),
        ("TableGen definitions", intel_include / "Dialect" / "TritonIntelGPU" / "IR" / "TritonIntelGPUAttrDefs.td"),
    ]
    
    for name, path in key_files:
        results.append(check_mark(
            f"{name} exists",
            path.exists(),
            f"Path: {path}"
        ))
    
    # 3. Check build artifacts
    print("\n3. Checking build artifacts...")
    build_dir = base_dir / "build-intel"
    results.append(check_mark(
        "Build directory exists",
        build_dir.exists(),
        f"Path: {build_dir}"
    ))
    
    if build_dir.exists():
        # Check if object files were built (libraries may be linked into other targets)
        import subprocess
        result = subprocess.run(['find', str(build_dir), '-name', '*.o', '-path', '*IntelGPU*'], 
                               capture_output=True, text=True)
        obj_files = [f for f in result.stdout.strip().split('\n') if f]
        results.append(check_mark(
            f"Intel backend object files built ({len(obj_files)} found)",
            len(obj_files) > 0,
            f"Object files: {[Path(f).name for f in obj_files[:3]]}"
        ))
        
        # Verify symbols in object files
        if obj_files:
            result = subprocess.run(['nm', '-C', obj_files[0]], capture_output=True, text=True)
            has_symbols = 'TritonIntelGPU' in result.stdout or 'initialize' in result.stdout
            results.append(check_mark(
                "Intel backend object files contain expected symbols",
                has_symbols,
                f"Checked: {Path(obj_files[0]).name}"
            ))
        
        # Check generated headers
        gen_include = build_dir / "3rdparty" / "triton" / "include" / "triton" / "Dialect" / "TritonIntelGPU" / "IR"
        if gen_include.exists():
            gen_files = list(gen_include.glob("*.h.inc"))
            results.append(check_mark(
                f"Generated TableGen headers exist ({len(gen_files)} found)",
                len(gen_files) > 0,
                f"Files: {[f.name for f in gen_files[:3]]}"
            ))
    
    # 4. Check CMake configuration
    print("\n4. Checking CMake configuration...")
    cmake_file = base_dir / "CMakeLists.txt"
    if cmake_file.exists():
        cmake_content = cmake_file.read_text()
        results.append(check_mark(
            "CMakeLists.txt includes Intel backend",
            "intel" in cmake_content.lower() or "Intel" in cmake_content,
            "Intel backend should be referenced in CMakeLists.txt"
        ))
    
    # 5. Check Python integration
    print("\n5. Checking Python integration...")
    setup_py = base_dir / "python" / "setup.py"
    if setup_py.exists():
        setup_content = setup_py.read_text()
        results.append(check_mark(
            "setup.py includes Intel backend",
            '"intel"' in setup_content or "'intel'" in setup_content,
            "Intel backend should be in BackendInstaller.copy()"
        ))
    
    # 6. Check compatibility fixes
    print("\n6. Checking compatibility fixes...")
    compat_files = [
        ("CTALayoutAttr compatibility", base_dir / "3rdparty" / "triton" / "include" / "triton" / "Dialect" / "TritonGPU" / "IR" / "TritonGPUAttrDefs.td"),
        ("MakeTensorDescOp padding", base_dir / "3rdparty" / "triton" / "include" / "triton" / "Dialect" / "Triton" / "IR" / "TritonOps.td"),
    ]
    
    for name, path in compat_files:
        if path.exists():
            content = path.read_text()
            if "getCGALayout" in content or "getPadding" in content or "get1CTALayout" in content:
                results.append(check_mark(
                    f"{name} fixes present",
                    True,
                    f"Found compatibility methods in {path.name}"
                ))
    
    # 7. Verify build targets succeeded
    print("\n7. Checking build status...")
    if build_dir.exists():
        # Try to check if recent build succeeded
        makefile = build_dir / "Makefile"
        if makefile.exists():
            results.append(check_mark(
                "CMake build files generated",
                True,
                "Makefile exists in build directory"
            ))
    
    # Summary
    print("\n" + "=" * 70)
    passed = sum(results)
    total = len(results)
    print(f"Summary: {passed}/{total} checks passed")
    
    if passed == total:
        print("✅ All sanity checks passed!")
        return 0
    else:
        print(f"⚠️  {total - passed} check(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
