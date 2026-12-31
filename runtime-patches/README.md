# Desktop runtime

The driver uses the [shared runtime](https://github.com/cat99sky/twilight-princess-hd-recomp/tree/661056590dcab025df91ca8366575f6b21c9dc20) at `6610565`. It applies the desktop patches automatically. Manual patching is unnecessary.

## Build and verification

- Files 01–06 correspond to [upstream PR #9](https://github.com/cat99sky/twilight-princess-hd-recomp/pull/9) and are already included in the pinned revision. The verification command replays them from [the upstream base](https://github.com/cat99sky/twilight-princess-hd-recomp/tree/2b1a6adba01279d7b0b6e174242db3a117c978e3).
- Files 07–15 define the desktop configuration, including the renderer, controller mappings, local language selection and runtime-only build targets.
- Run `python yww.py check-patches` to verify all 15 files in a temporary sparse checkout. The expected Git tree is `2fda61e36aba3bd4202c3da72b474b235e077bd7`. The tree ID includes the object IDs of omitted files.
- Run `python yww.py fetch` to prepare the managed checkout under `.build/runtime`. Keep that directory clean. See the [build guide](../docs/BUILD.md) for tests that use placeholders.

## Rendering and frame pacing

See the [build guide](../docs/BUILD.md) for the no-game build and the [renderer regression guide](https://github.com/cat99sky/twilight-princess-hd-recomp/blob/661056590dcab025df91ca8366575f6b21c9dc20/docs/yww-vulkan-regression.md) for coverage.

The renderer uses the bundled Cemu Latte translator and follows [Cemu's Vulkan stage layout](https://github.com/cemu-project/Cemu/blob/c9f3f1b43562e819a393f1cc92ce877484aeb368/src/Cafe/HW/Latte/Renderer/Vulkan/VulkanPipelineCompiler.cpp) and [clear-as-depth handling](https://github.com/cemu-project/Cemu/blob/c9f3f1b43562e819a393f1cc92ce877484aeb368/src/Cafe/HW/Latte/Renderer/RendererCore.cpp#L12-L80).

Pipeline warmup follows Cemu's [stable pipeline replay](https://github.com/cemu-project/Cemu/blob/c9f3f1b43562e819a393f1cc92ce877484aeb368/src/Cafe/HW/Latte/Renderer/Vulkan/VulkanPipelineStableCache.cpp) and [background compilation](https://github.com/cemu-project/Cemu/blob/c9f3f1b43562e819a393f1cc92ce877484aeb368/src/Cafe/HW/Latte/Renderer/Vulkan/RendererShaderVk.cpp).

The JP v32 table contains archive paths, byte ranges, checksums and graphics state. Shader programs are read from the player's local game files. The particle reader uses the [GFAC layout](https://www.3dbrew.org/wiki/GFAC) and [gfarch-rs format reference](https://github.com/Swiftshine/gfarch-rs/blob/main/src/lib.rs). Missing or invalid data falls back to on-demand compilation.

To compare frame times, use an isolated save and the same route through 1-1. Set `WWHD_LOG_SLOW_SWAP=0.001` and `WWHD_PROFILE=1`, capture stderr to a local file, and run `python check_pacing.py run.log`. The checker expects samples through swap 9000. Set `WWHD_VK_PREWARM=0` to compare on-demand compilation. Keep raw logs local.

## License and credits

The patches retain the runtime's [MPL 2.0 license](../LICENSE) and [credits](https://github.com/cat99sky/twilight-princess-hd-recomp/blob/661056590dcab025df91ca8366575f6b21c9dc20/CREDITS.md), including the work of the ZeldaWWHDRecomp and Cemu contributors.
