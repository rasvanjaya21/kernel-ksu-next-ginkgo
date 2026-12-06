# kernel-ksu-next-ginkgo

Automated GitHub Actions kernel builder (SukiSU-Nova & KernelSU-Next with manual hooks) for **Redmi Note 8 (`ginkgo`)** running **Project Infinity-X 3.12 (Android 16)**.

## Target Reference
- **Device:** `ginkgo` (Redmi Note 8, `sm6125`, Non-A/B, boot header v2)
- **ROM:** Project Infinity-X 3.12 (Android 16, `BP4A.251205.006`)
- **Upstream Kernel:** [`tejas101k/android_kernel_xiaomi_sm6125`](https://github.com/tejas101k/android_kernel_xiaomi_sm6125) (`kmain`)
- **Defconfig:** `vendor/trinket-perf_defconfig vendor/xiaomi-trinket.config vendor/ginkgo.config`
- **Kernel Image:** `Image.gz` (packed via AnyKernel3 `split_boot` + `flash_boot`)

## Workflows
- `.github/workflows/build-sukisu.yml`: Builds SukiSU-Nova (`builtin`) with full 4.14 manual hooks and optional KPM patch (`patch_linux`).
- `.github/workflows/build-ksun.yml`: Builds KernelSU-Next (`legacy`) with full 4.14 manual hooks.
