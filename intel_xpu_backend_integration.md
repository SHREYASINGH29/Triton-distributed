## Intel XPU backend integration pla
- **Repos**:  
  - Triton-distributed: `/home/jovyan/integrateIntel/Triton-distributed`  
  - Intel XPU backend: `/home/jovyan/intel-xpu-backend-for-triton`

### 1. Preconditions and version alignment

- Ensure both trees are already checked out:
  - `Triton-distributed/3rdparty/triton` (ByteDance Triton fork).
  - `intel-xpu-backend-for-triton` (Intel XPU backend for Triton).
- Confirm both use the same LLVM commit:
  - `Triton-distributed/3rdparty/triton/cmake/llvm-hash.txt`
  - `intel-xpu-backend-for-triton/cmake/llvm-hash.txt`
- Keep `3rdparty/triton` as the canonical Triton copy used by Triton-distributed; treat Intel’s repo as the source of the XPU backend code.

### 2. Choose integration mode

- **Option A – In-tree backend (recommended)**  
  - Treat Intel XPU as an additional codegen backend under `3rdparty/triton/third_party/intel`.
  - CMake sees it via `TRITON_CODEGEN_BACKENDS` (e.g. `nvidia;amd;intel`).
  - Python packaging wires it via `BackendInstaller.copy([...])` in `python/setup.py`.

- **Option B – External plugin backend (more decoupled)**  
  - Keep Intel’s backend outside the Triton-distributed tree and point `TRITON_PLUGIN_DIRS` at it.
  - Require a `backend/name.conf` file that contains the backend name (`intel`).
  - CMake and `python/setup.py` already know how to load such plugins.

The remaining steps assume **Option A**; for Option B, see the explicit notes in each section.

### 3. Bring Intel backend into Triton-distributed (Option A)

1. Create an in-tree Intel backend directory:
   - Target path: `Triton-distributed/3rdparty/triton/third_party/intel/`.
   - Populate it either by:
     - Copying `intel-xpu-backend-for-triton/third_party/intel/*` into that directory, or
     - Adding `intel-xpu-backend-for-triton` (or just its `third_party/intel`) as a git submodule under `3rdparty/triton/third_party/intel`.
2. Ensure the following Intel directories are present in that new location:
   - `backend/` (compiler/driver entry points and BC files).
   - `language/intel/` (Python language extensions).
   - `tools/intel/` (compiler/link helpers).
   - `include/`, `lib/`, `unittest/`, etc.

### 4. CMake integration

1. **Expose Intel headers in the Triton-distributed top-level CMake:**
   - File: `Triton-distributed/CMakeLists.txt`.
   - There are existing include dirs for NVIDIA/AMD:
     - `3rdparty/triton/third_party/amd/include`
     - `3rdparty/triton/third_party/nvidia/include`
   - Add a similar include for:
     - `3rdparty/triton/third_party/intel/include`

2. **Enable Intel in `TRITON_CODEGEN_BACKENDS`:**
   - Backends are controlled by `TRITON_CODEGEN_BACKENDS` in:
     - `Triton-distributed/CMakeLists.txt`
     - `Triton-distributed/3rdparty/triton/CMakeLists.txt`
   - Configure CMake with Intel added, for example:
     - `-DTRITON_CODEGEN_BACKENDS="nvidia;amd;intel"`
   - This causes the existing loops:
     - `foreach(CODEGEN_BACKEND ${TRITON_CODEGEN_BACKENDS}) add_subdirectory(.../${CODEGEN_BACKEND}) endforeach()`
     - to pull in `third_party/intel` alongside `nvidia` and `amd`.

3. **(Option B – plugin mode instead):**
   - Leave Intel’s backend in its own tree, e.g. `/home/jovyan/intel-xpu-backend-for-triton/third_party/intel`.
   - Ensure `backend/name.conf` exists in that tree and contains the single line `intel`.
   - Configure CMake with:
     - `-DTRITON_PLUGIN_DIRS=/home/jovyan/intel-xpu-backend-for-triton/third_party/intel`
   - The existing plugin logic in `CMakeLists.txt` will:
     - Read `backend/name.conf`.
     - Append the backend name to `TRITON_PLUGIN_NAMES`.
     - Call `add_subdirectory(${PLUGIN_DIR} ...)` for that backend.

### 5. Python packaging integration (`python/setup.py`)

1. **Include Intel in the in-tree backends list (Option A):**
   - File: `Triton-distributed/python/setup.py`.
   - There is a `backends` list built from:
     - `backends = [*BackendInstaller.copy(["nvidia", "amd"]), *BackendInstaller.copy_externals()]`
   - Extend the `BackendInstaller.copy([...])` call to also include `"intel"`:
     - Conceptually: `BackendInstaller.copy(["nvidia", "amd", "intel"])`.
   - Effects:
     - `3rdparty/triton/third_party/intel/backend/` is linked to:
       - `3rdparty/triton/python/triton/backends/intel`.
     - `third_party/intel/language/intel/` is surfaced under:
       - `triton.language.extra`.
     - `third_party/intel/tools/intel/` is surfaced under:
       - `triton.tools.extra`.

2. **Keep CMake backend selection in sync:**
   - `setup.py` constructs `TRITON_CODEGEN_BACKENDS` from the in-tree backends:
     - `-DTRITON_CODEGEN_BACKENDS=";".join([b.name for b in backends if not b.is_external])`
   - Adding `"intel"` to `BackendInstaller.copy([...])` automatically ensures:
     - CMake is invoked with `-DTRITON_CODEGEN_BACKENDS=nvidia;amd;intel` when building via `setup.py`.

3. **(Option B – plugin mode instead):**
   - Do not list `"intel"` in `BackendInstaller.copy([...])`.
   - Ensure `TRITON_PLUGIN_DIRS` is set in the environment when running:
     - `pip install -e .` or `python setup.py bdist_wheel`.
   - Example:
     - `TRITON_PLUGIN_DIRS=/home/jovyan/intel-xpu-backend-for-triton/third_party/intel`.
   - The existing `BackendInstaller.copy_externals()` logic will:
     - Read `backend/name.conf` to discover the backend name (`intel`).
     - Wire its `backend/`, `language/`, and `tools/` directories into the installed Triton package.

### 6. Build and validation steps

1. **Environment/toolchain setup:**
   - Follow Intel’s backend README to install and configure:
     - SYCL / Level Zero runtime.
     - Any required `PATH` / `LD_LIBRARY_PATH` / `ONEAPI_ROOT`-style environment variables.
   - Ensure the same environment also satisfies Triton-distributed’s NVIDIA/AMD build requirements if those are enabled.

2. **Configure and build Triton-distributed with Intel enabled:**
   - From a clean build directory, configure with at least:
     - `-DTRITON_BUILD_PYTHON_MODULE=ON`
     - `-DTRITON_BUILD_DISTRIBUTED=ON`
     - `-DTRITON_CODEGEN_BACKENDS="nvidia;amd;intel"` (or rely on `setup.py` to set this).
     - `-DTRITON_PLUGIN_DIRS=...` if using plugin mode.
   - Build normally with your chosen generator (e.g. Ninja).

3. **Python install and sanity checks:**
   - From `Triton-distributed/python`:
     - Install in editable or wheel mode (e.g. `pip install -e .`).
   - In Python, verify:
     - `import triton; import triton.backends` works.
     - The Intel/XPU backend is discoverable according to Intel’s documentation.
   - Run a simple Triton kernel targeting XPU to validate both compilation and runtime.

