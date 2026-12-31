# Source provenance and third-party notices / 来源与许可

This is an independently initialized source repository. The first commit packages earlier work from other projects. Consult the linked histories for authorship. Retain the original notices and [Mozilla Public License 2.0](LICENSE) with covered source. See [scope](NOTICE.md) and the [license text online](https://www.mozilla.org/en-US/MPL/2.0/).

本仓库独立初始化，首次提交包含上游成果。原作者和历史见以下链接。请保留文件中的版权声明及许可。开源范围不含原游戏、商标、翻译包和本地生成的游戏代码。

## Included source

* [cat99sky/woolly-world-recompiled at 7f2f724](https://github.com/cat99sky/woolly-world-recompiled/tree/7f2f724e258fa1ad16bed15c89e9bb156a1dac87) — MPL-2.0. Basis for the driver, validation, pacing checks and [patches 01–10](https://github.com/cat99sky/woolly-world-recompiled/tree/7f2f724e258fa1ad16bed15c89e9bb156a1dac87/runtime-patches). [Contributor history](https://github.com/cat99sky/woolly-world-recompiled/commits/7f2f724e258fa1ad16bed15c89e9bb156a1dac87/).
* Desktop changes here include launcher and import tools, language and profile management, dependency checks, driver changes, tests, documentation and patches 11–15. See the [patch map](runtime-patches/README.md). Changes to covered files are available under MPL-2.0. The green yarn emblem was generated for this project with OpenAI image generation. It uses no official art.

## Fetched for local builds

* [Shared runtime at 6610565](https://github.com/cat99sky/twilight-princess-hd-recomp/tree/661056590dcab025df91ca8366575f6b21c9dc20) — MPL-2.0 with separate third-party components. Thanks to [AsadSi](https://github.com/AsadSi/twilight-princess-hd-recomp), [ZeldaWWHDRecomp](https://github.com/ZeldaWWHDRecomp/ZeldaWWHDRecomp), [Cemu](https://github.com/cemu-project/Cemu) and their contributors. See the [runtime credits](https://github.com/cat99sky/twilight-princess-hd-recomp/blob/661056590dcab025df91ca8366575f6b21c9dc20/CREDITS.md) and additional credits in the patches.
* [Runtime third-party tree](https://github.com/cat99sky/twilight-princess-hd-recomp/tree/661056590dcab025df91ca8366575f6b21c9dc20/runtime/third_party) — Cemu files (MPL-2.0), fmt (MIT with optional exception), Dear ImGui (MIT), metal-cpp (Apache-2.0) and xxHash (BSD-2-Clause). See each directory for its notices.

| Build input | Upstream terms |
| --- | --- |
| [SDL 3.4.18](https://github.com/libsdl-org/SDL/tree/release-3.4.18) | zlib, see bundled notices |
| [glslang 16.0.0](https://github.com/KhronosGroup/glslang/blob/16.0.0/LICENSE.txt) | Multiple notices by component |
| [zlib 1.3.1](https://github.com/madler/zlib/tree/v1.3.1) | zlib |
| [LZ4 1.10.0](https://github.com/lz4/lz4/tree/v1.10.0) | BSD-2-Clause for the library |
| [Vulkan-Headers 952f776](https://github.com/KhronosGroup/Vulkan-Headers/blob/952f776f6573aafbb62ea717d871cd1d6816c387/LICENSE.md) | Apache-2.0 or MIT by file |
| [LLVM-MinGW 20261215](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261215) | Component terms, including LLVM’s Apache-2.0 with LLVM exceptions |
| [CMake 3.31.6](https://pypi.org/project/cmake/3.31.6/) and [Ninja 1.13.2](https://pypi.org/project/ninja/1.13.2/) | CMake BSD-3-Clause, Ninja Apache-2.0, additional wheel notices |

See [dependency pins](dependencies.py) for download URLs and checksums. These summaries do not replace the full upstream terms. System drivers, SDKs and platform packages have their own terms. The public source archive excludes the dependency cache and offline bundle.
