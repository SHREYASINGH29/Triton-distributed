## Triton-distributed Intel build notes

- **Date**: 2026-01-29
- **Environment**: Conda env `integrate`
- **Repository root**: `/home/jovyan/integrateIntel/Triton-distributed`

### Step 1 – Pin LLVM commit used by Triton submodule

- **Action**: Updated the LLVM commit hash used by the embedded Triton submodule:
  - **File changed**: `/home/jovyan/integrateIntel/Triton-distributed/3rdparty/triton/cmake/llvm-hash.txt`
  - **Old value**: `8957e64a20fc7f4277565c6cfe3e555c119783ce`
  - **New value**: `0729a74e66aeeb7a9839d80bfd64fc49b2e69f52`
- **Reason**: `3rdparty/triton/scripts/build-llvm-project.sh` reads this file (via $LLVM_COMMIT_HASH`) to decide which LLVM revision to clone and build.


### Step 2 – Install Python-level build dependencies in `integrate` env

- **Action**:
  - Removed any pre-existing Triton packages from the `integrate` environment:
    - Command: `pip uninstall -y triton triton_dist` (both were not installed, so only warnings were emitted).
  - Ensured required Python packages for the NVIDIA build are present:
    - Command: `pip install cuda.core==0.2.0 cuda-python==12.4 nvidia-nvshmem-cu12==3.3.9 Cython==0.29.24 nvshmem4py-cu12==0.1.2 setuptools==69.0.0 wheel pybind11`
    - Result: All dependencies were already satisfied in the `integrate` environment.
- **Reason**:
  - Uninstalling `triton`/`triton_dist` avoids conflicts between upstream Triton and the local Triton-distributed build.
  - Matching the dependency set from `docs/build.md` ensures compatibility with the project’s expected toolchain and NVSHMEM bindings.


### Step 4 – Align Triton versions between Triton-distributed and Intel XPU backend

- **Action**:
  - Verified the Triton fork used by Triton-distributed:
    - Location: `/home/jovyan/integrateIntel/Triton-distributed/3rdparty/triton`
    - Remote: `https://github.com/ByteDance-Seed/triton.git`
    - HEAD commit: `cea556dfc` (`[Refactor] cleanup shmem and libdevice related part (#12)`)
    - LLVM hash: `0729a74e66aeeb7a9839d80bfd64fc49b2e69f52` (`cmake/llvm-hash.txt`)
  - Cloned Intel XPU backend for Triton:
    - Repo: `https://github.com/intel/intel-xpu-backend-for-triton.git`
    - Local path: `/home/jovyan/intel-xpu-backend-for-triton`
    - HEAD commit: `612bf9e42` (`Remove commented out code and fix difference (#5929)`)
    - LLVM hash: `0729a74e66aeeb7a9839d80bfd64fc49b2e69f52` (`cmake/llvm-hash.txt`)
- **Reason**:
  - Both ByteDance Triton fork and Intel XPU backend are already aligned on the **same LLVM commit** (`0729a74e…`), which greatly reduces friction for integration.
  - Version skew is now primarily in Triton frontend / backend code, not in LLVM, which informs how we plan the backend merge.

### Step 5 – High-level integration strategy for Intel XPU backend

- **Action**:
  - Compared the top-level `CMakeLists.txt` of:
    - ByteDance Triton fork: `/home/jovyan/integrateIntel/Triton-distributed/3rdparty/triton/CMakeLists.txt`
    - Intel XPU backend for Triton: `/home/jovyan/intel-xpu-backend-for-triton/CMakeLists.txt`
  - Noted that both:
    - Use the same CMake structure (`TRITON_CODEGEN_BACKENDS`, `TRITON_BUILD_PYTHON_MODULE`, `TRITON_BUILD_PROTON`, `TRITON_BACKENDS_TUPLE`).
    - Expect backend implementations under `third_party/<backend_name>` wired via:
      - `foreach(CODEGEN_BACKEND ${TRITON_CODEGEN_BACKENDS}) add_subdirectory(third_party/${CODEGEN_BACKEND}) endforeach()`
  - Observed that Intel’s fork adds XPU-related code in its own `lib/`, `include/`, `third_party`, and `python` trees but keeps the backend wiring pattern identical.
- **Reason / Plan**:
  - Because the CMake backend mechanism is the same, we can integrate Intel XPU support into the ByteDance Triton fork by **copying the XPU-specific backend directories (and associated headers/libs) from Intel’s fork into `3rdparty/triton`** and then selecting the appropriate `TRITON_CODEGEN_BACKENDS` at build time.
  - This avoids replacing the entire Triton fork and instead incrementally augments ByteDance’s Triton with an additional backend, while preserving Triton-distributed’s existing NVIDIA/AMD/proton/distributed backends.
