# UniXNU Marble · os27

[English](README.md) · **繁體中文**

適用於 **Redmi Note 12 Turbo / POCO F5**（`marble`，Snapdragon SM7475，Adreno 725）的 `os27` 實驗性移植。本倉庫與配套的 [NativeMetal（`os27`）](https://github.com/FoXLinne/NativeMetal) 均使用 `os27` 分支。開發版採用 RootStage2 常駐 USB，韌體佔用親和編號 `0x100` 的核心，XNU 使用七核。

## 鳴謝與貢獻歸屬

**特別鳴謝 [FoXLinne](https://github.com/FoXLinne)（`kaedehoshimi`）以及上游 [UniXNU](https://github.com/UniXNU) 專案，完成整個 `marble` `os27` 核心移植。** 本倉庫絕大部分子系統——包括七核 XNU 啟動、16 KiB 分頁、UEFI / RootStage2 常駐 USB、UFS、四層 120 Hz DPU 合成與 Metal 視訊路線、Adreno 725 + NativeMetal（AIR v13）、WCN6855 Wi-Fi + 公鑰 SSH、基礎高通基頻／`unixnu-xigua` 整合、AudioReach / AW88263 / 觸感、SLPI / 電源 / 休眠、D83 遷移與 runtime services，以及持久開機紀錄——全部都是 **FoXLinne**（`FoXLinne/UniXNU-marble` 至 `8013d50c`，以及 `FoXLinne/NativeMetal` `os27` `fdc726f`）的上游成果，並參考 [UniXNU/UniXNU-fuxi](https://github.com/UniXNU/UniXNU-fuxi)。

本 fork（`sing0626`）僅在 FoXLinne 的完整基礎之上，加上少量針對性修補。上游來源記錄見 [upstream_revisions.json](upstream_revisions.json)、[source_origins.json](source_origins.json) 及 [porting.toml](porting.toml)。

```sh
git remote add upstream https://github.com/UniXNU/UniXNU-fuxi.git
git fetch --no-tags upstream
```

## 目前進度與分工

### 上游已完成基礎（FoXLinne / `kaedehoshimi`）

| 子系統 | 上游實作內容 |
| --- | --- |
| CPU 與記憶體 | 七核 XNU（韌體保留 `0x100`）、16 KiB 分頁、`memory-outside=1`、Apps SMMU（`ArmSmmu4K`） |
| 開機與 USB | UEFI + DarwinBoot + RootStage2 常駐 USB（`rootstage-runtime-usb=3`）、`boot_b` 持久啟動配置 |
| 儲存 | `MarbleUfs.cpp`、`MarbleRootDisk.cpp`，分離系統卷與持久 Data 卷（`profiles/storage.json`） |
| 顯示 | `1080 × 2400` 120 Hz DPU 四層合成（`VIG0`–`VIG3`、`LM0`），支援 BGRA / UBWC4 BGRA / `l10r` / `RGhA`、VBlank latching（`72878a6d`），不支援的視訊圖層轉交 Metal（`7d0285f9`） |
| GPU | Adreno 725 + GMU、DCVS（`312ac1de`）、fragment progress tracking 與 host-page 對齊 GPU 映射（`41d46acb`）、NativeMetal `os27`（`fdc726f`）及 AIR v13 持久著色器快取 |
| Wi-Fi 與 SSH | WCN6855 Wi-Fi（`marble-wifi=4`、`marble-wlan-batch=1`）、訊號回報與本地網路識別（`654b9e62`）、純公鑰 SSH（`14d56d51`） |
| 行動通訊基礎 | `QcomBaseband-marble` 與 `unixnu-xigua` 整合（`marble-modem=1`、`marble-online=1`、`marble-ipa-stage=98`）、QRTR/IPA 數據與語音管道 |
| 音訊與觸感 | AudioReach、AW88263 揚聲器、麥克風、通話鏈路、揚聲器處理與觸感播放調校（`03f538cf`） |
| 感測器與電源 | SLPI、感測器註冊表、HID、自動亮度、充電、電量遙測與休眠（`marble-power=1`、`marble-sleep=1`） |
| 系統與診斷 | D83 平台遷移（`444018a6`）、runtime services（`14d56d51`）、截斷 IPA 下載拒絕（`94099cdc`）、持久開機紀錄與常駐擷取（`4bff6909`） |

### 本 Fork 新增（`sing0626`）

在 FoXLinne `8013d50c` 之上，本 fork 只新增以下 6 個針對性 commit 及移植紀錄檔：

- **高通 A/B 槽位切換（`4e0a1c81`）**：新增精確對應高通邏輯的 `b -> a` 槽位切換與 sysctl（`MarbleSlotCore.h`、`MarbleSlotCtl.inc`、`MarbleUfs.cpp`）。
- **原生冷重啟（`99d22e55`）**：在 `package/RuntimeUsb.cpp` 新增 `native_marble_reboot_cold` 供雙系統重置使用。
- **5G SA NAS 與 CMHK D83 電訊商 overlay（`38ef9743`）**：新增 `patches/modem/marble-sa-nas.patch`、CMHK D83 carrier overlay 與 modem trial 目錄權限（`MarbleManifestProbe.inc`、`MarbleMetal.c`）。
- **藍牙位址提早發佈與 `qbt` 探測（`f09c5b4a`）**：提早發佈藍牙位址、於 `board.toml` 啟用 `qbt=1` 探測，以及 `MarbleSetupPolicy.c` MobileGestalt 遷移（藍牙仍在開發中，舊文件曾標示 `bluetooth=0`）。
- **IPA staging 修復（`39a72023`）**：改將 IPA 暫存於共用 `/private/var/tmp` 並加上 `no-sandbox` entitlement（`apps/Installer/Staging.m`、`build.py`、`main.m`）。
- **24B119 D83 核心預連結符號（`90130735`）**：補上 9 個已驗證的 24B119 D83 核心符號至 `XnuPrelink/kernel/fileset-kernel-symbols.json`。
- **移植紀錄（`porting.toml`）**：補齊 14 個子系統的結構化 UniXNU 移植紀錄並通過上游 `scripts/porting-record.py` 驗證。

## 建置

在工作區根目錄執行：

```sh
./marble build
./marble
```

| 路徑 | 用途 |
| --- | --- |
| `work/UniXNU-marble` | 裝置程式碼、板級設定、韌體與修補檔 |
| `work/upstream/NativeMetal` | Metal、AIR、IR3、PM4 與 XNU 提交程式碼 |
| `outputs/UniXNU_marble/inputs` | 本機核心 SDK、系統卷、韌體、裝置身份與執行資源 |
| `outputs/UniXNU_marble/build` | 編譯中間檔、著色器快取與打包目錄 |
| `outputs/UniXNU_marble/development/marble.img` | Fastboot 啟動與刷寫映像 |
| `outputs/UniXNU_marble/development/kernel.macho` | 同版核心，供符號解析與除錯 |
| `outputs/UniXNU_marble/development/image.json` | 映像、啟動參數、系統卷與硬體清單 |

### 本機輸入

建置主機需使用 macOS、Xcode 與 iPhoneOS SDK、Python 3.11+、Homebrew LLVM、LLD、`dtc`、`mtools`、Rust 1.98.0 與 `rust-src`。USB 工具使用工作區 `tools/marble-build/venv`、`libusb` 與 Android Platform Tools。請於 `outputs/UniXNU_marble/inputs` 自行準備以下檔案：

| `inputs/` 下路徑 | 內容 |
| --- | --- |
| `sdk/` | XNU 原始碼與建置樹、匯出表、核心集合、板級編譯紀錄、感測器註冊表 |
| `kernel/` | XNU `core.a` 與板級初始靜態庫 |
| `system/ipsw/` | 系統磁碟、裝置樹與系統信任快取 |
| `system/os`、`system/cryptex` | 指向已掛載卷根目錄的連結 |
| `system/libraries.json`、`system/dyld-pins.json` | 系統 Metal 函式庫索引與 dyld 快取中繼資料 |
| `runtime/` | 配套的 `runtime.gpuaddon`、`owner.trustcache` 與 `report.json` |
| `mesa-source`、`mesa-build`、`mesa-host` | Mesa 原始碼、裝置編譯與主機編譯產物 |
| `firmware/` | `uefi/` 內的開機引導程式、`adsp2.mbn` 與 `slpi2.mbn` |
| `board.json`、`identity.adt` | 安裝資料與本機身份 |

蜂窩組件使用 `work/upstream/QcomBaseband-marble` 與 `work/upstream/unixnu-xigua`；語音校準來自 `cache/marble-voice-local/packs`；介面裝置樹來自 `cache/device-identity/d37`。裝置專屬輸入、簽署材料與除錯紀錄只保留在本機。

## 啟動與刷寫

`./marble bootloader` 透過 RootStage2 協定發送 `reboot-bootloader` 並輸出匹配的 Fastboot 序號；處於 Fastboot 時可執行 `./marble boot` 臨時啟動。

持久啟動使用 B 槽（會覆寫 `boot_b` 並切換至 B 槽，需先安裝配套系統卷與 Data 卷）：

```sh
./marble bootloader
serial=$(fastboot devices | awk '$2 == "fastboot" {print $1}')
fastboot -s "$serial" flash boot_b outputs/UniXNU_marble/development/marble.img &&
fastboot -s "$serial" set_active b &&
fastboot -s "$serial" reboot
```

## 設定與圖形驅動

- [board.toml](board.toml) 定義裝置樹、啟動參數與分割區容量。
- [porting.toml](porting.toml) 記錄 14 個子系統狀態與上游／fork 分工歸屬。
- [profiles/system.json](profiles/system.json) 定義系統版本與磁碟資源；[profiles/os/kernel/profile.toml](profiles/os/kernel/profile.toml) 定義核心 ABI、部署目標與預連結輸入；[profiles/storage.json](profiles/storage.json) 記錄 Data 卷身份與容量。
- [scripts/build_device.py](scripts/build_device.py) 編譯板級驅動、音訊與基頻綁定、IOKit 服務、NativeMetal 與介面函式庫，並組裝系統服務與桌布。

顯示合成採用 [GopFramebuffer `94af491`](https://github.com/UniXNU/GopFramebuffer/commit/94af491) 的圖層校驗與幀同步邏輯。SM7475 使用 `VIG0`–`VIG3`、`LM0`、視訊模式垂直同步中斷與 12 個 32 MiB 映射槽，支援 BGRA、UBWC4 BGRA、`l10r` 與 `RGhA`（YUV 轉換交由 Metal）。NativeMetal 旋轉寫入時以 `UBW0` 清理舊配對，局部繪製保留原畫面，主機預編譯器與裝置驅動共用 AIR 原始碼與第 13 版快取格式。

## 維護

系統升級時替換系統清單、對應磁碟與掛載卷、系統函式庫索引、dyld 快取資料與執行資源；核心 ABI 變更時同步 SDK、預連結符號、修補檔與音訊綁定。配套 NativeMetal 版本為 [fdc726f](https://github.com/FoXLinne/NativeMetal/commit/fdc726f)（記錄於 `gpu-build.json`）。

- 元件來源：[source_origins.json](source_origins.json) · 蜂窩來源：[package/xigua/UPSTREAM.json](package/xigua/UPSTREAM.json) · 上游版本：[upstream_revisions.json](upstream_revisions.json)

```sh
git -C work/UniXNU-marble log --first-parent --oneline
```
