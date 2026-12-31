# Platform support and known limitations

The desktop runtime targets the Japanese Wii U v32 release at 60 Hz. It requires an extracted game directory or a personal ZIP with the same layout. See the [build guide](BUILD.md) for system requirements.

| Platform | Verified scope |
| --- | --- |
| Windows x64 | Native build, launcher, Switch Pro detection, World 1-1 completion, save reload, entry into 1-2 and independent save slots. |
| Linux x86-64 | Ubuntu under WSL2 reached the save selection screen with Mesa llvmpipe. Hardware GPU performance on this desktop build remains unverified. |
| macOS Apple Silicon | Experimental MoltenVK build path. Build and gameplay remain unverified on a Mac. |

## Gameplay and controls

Full-game completion and independent local multiplayer remain unverified. Automatic controller selection combines inputs for player one. Keyboard and virtual SDL controller tests cover both layouts, all 25 actions, dead zones, disconnect and reconnect. Individual wireless devices may behave differently.

Use the game's own save slots. Emulator-style snapshots are unavailable. See [controls and save backups](DESKTOP.md).

## Rendering

The renderer uses Vulkan geometry shaders. Background compilation can delay brief effects. Choose **Complete** in the Windows launcher to wait for compilation. Higher internal resolution increases GPU work and does not guarantee a particular frame rate. See the [runtime reference](../runtime-patches/README.md) for rendering and diagnostic details.

## Reporting an issue

Include the operating system, graphics card and driver, scene, render scale and steps to reproduce. For save issues, describe whether you restarted the game before loading. Only attach a reviewed diagnostic JSON. Keep game files, generated source, saves, raw logs and captures private.
