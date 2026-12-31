# Desktop build

The checkout needs Python 3.11+, Git 2.37+ with partial clone and sparse checkout, CMake 3.24+, Ninja and a C++20 Clang toolchain. The pinned CMake configuration builds SDL3, glslang, zlib and LZ4 as needed. Vulkan headers and a loader are required. The renderer needs a compatible GPU and driver. Reduce parallelism to `CMAKE_BUILD_PARALLEL_LEVEL=2` on machines with limited RAM.

## Windows x64

Install PowerShell 7, Git and Python 3.11+ with pip on PATH. The launcher uses the system .NET Framework 4.x WPF compiler. Install a current GPU driver with the Vulkan loader. Use a short ASCII path, for example `C:\dev\woolly`. Double-click `Start.cmd` or run `./bootstrap.ps1` in PowerShell 7. Use `./bootstrap.ps1 -PrepareOnly` to prepare without opening the window. The script installs pinned CMake and Ninja wheels locally with pip. It also prepares the [LLVM-MinGW toolchain](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261215) and [Vulkan headers](https://github.com/KhronosGroup/Vulkan-Headers) under `.build/`. The launcher opens before compiling the runtime. Choose **Import folder** and select the directory containing both `code/pj023.rpx` and `content/`. The first import builds everything needed for play. Controller detection becomes available after the first build. Use **Rebuild** to retry an interrupted build without importing again.

If setup fails, run `./bootstrap.ps1` from a PowerShell 7 window to read the error. Check GitHub access, Python and pip, and writable disk space. If memory runs low, set `$env:CMAKE_BUILD_PARALLEL_LEVEL = 2` in that window and start again. Store save backups outside the checkout. See [controls and backups](DESKTOP.md).

## Linux x86-64

On Ubuntu 24.04 install the following packages and your GPU vendor's Vulkan driver.

```sh
sudo apt-get update
sudo apt-get install build-essential git python3 clang cmake ninja-build libvulkan-dev \
  libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev \
  libxss-dev libxtst-dev libxkbcommon-dev libasound2-dev libpulse-dev libudev-dev
```

## macOS Apple Silicon (experimental)

Install Xcode Command Line Tools and Homebrew. The Vulkan backend requires MoltenVK.

```sh
brew install python cmake ninja vulkan-headers vulkan-loader molten-vk
export CMAKE_PREFIX_PATH="$(brew --prefix)"
export VK_DRIVER_FILES="$(brew --prefix)/share/vulkan/icd.d/MoltenVK_icd.json"
```

Confirm that the ICD file exists on your machine. macOS support requires validation on real hardware.

## Local checks without a game

```sh
python3 -m unittest -v
python3 yww.py check-patches
python3 yww.py smoke
cmake --build .build/smoke/cmake --target input_map_test input_sdl_test
ctest --test-dir .build/smoke/cmake -R 'input_mapping|sdl_input' --output-on-failure
```

Use `python` on Windows. The smoke target uses placeholders. For a GPU check on a machine with a working display, run `.build/smoke/cmake/wwhd --renderer-smoke` with the platform extension if needed. The [workflow](../.github/workflows/ci.yml) builds with placeholders and runs input tests on three platforms. It does not upload binaries or use game data.

The driver requests a blobless fetch from the pinned GitHub remote. Sparse checkout selects the runtime and build inputs, translator scripts, notices and patch context. The separate installer, disc image extractor and documentation screenshots are excluded. The expected Git tree ID covers even the omitted paths. Keep local source changes separate from the managed checkout. To rebuild an imported game, run `python3 desktop.py build`. See [player data](SAVE_DATA.md) and [offline setup](TROUBLESHOOTING.md).
