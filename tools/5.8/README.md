# UE 5.8.4 兼容构建（26.12.20）

对应 `compat/26.12.20.json`。全部为**等长字节补丁**，不重编译原 DLL。

原版基线：官方 v1.1.0 `wickedmod.dll`，SHA-256
`3db6ee9212be653957a1ba7c503c2bf4cd148901a0f8019b854b215a3fff02ea`，1,127,424 字节。
目标游戏：`WickedIsland-Win64-Shipping.exe`，SHA-256
`d586ab7375f1eef38c5e8c9fc2893d78415084399df178a6ce1acbd9fab1ee8`，`++UE5+Release-5.8-CL-58902052`。

## 构建链（按顺序）

在仓库根目录建一个 `build/` 空目录，把原版 DLL 放进去命名为 `wickedmod.dll`，然后：

```bash
# v3：FName 语义修复 shim 装入新节 .wifx（RVA 0x11B000），物品库/生物库恢复
python -I tools/5.8/build_fix.py build/wickedmod.dll build/wickedmod_v3.dll

# v4：UClass::ClassDefaultObject 由 +0x110 改 +0x118
python -I tools/5.8/patch_bytes.py build/wickedmod_v3.dll build/wickedmod_v4.dll 0x2ba88=1801000000

# v5：42 处人物属性硬编码偏移重定向到 5.8（此版属性页仍会崩）
python -I tools/5.8/patch_stats.py build/wickedmod_v4.dll build/wickedmod_v5.dll

# v1.2.4 = v5 + 跳过 ProcessEvent 应用 GE 段 + .wifx 内加三组双向同步器
python -I tools/5.8/mk_v9.py
python -I tools/5.8/mk_v11.py
```

`mk_v9.py` / `mk_v11.py` 里 `SRC` / `DST` 是相对 `build/` 的固定文件名，所以要在仓库根目录执行。
`mk_v9.py` 负责：`.wifx` 由 0x200 扩到 0x200 并重写 shellcode（跳过 0x20023 的 GE 调用）、
`mk_v11.py` 负责：`.wifx` 扩到 0x400、写表驱动同步器（0x11B1C0）、改 0x20457 的 call。

产物 SHA-256：v1.2.4 = `8103e34d474cbd0c2370554d411f281062414862b4aaf5b10cfddc7818727b702`，1,128,448 字节。

## 运行期验证工具

需要 64 位 Python + 运行中的游戏，只读为主：

```bash
# 解析 BP_AttributesComponent 属性数组（步长 0x18，按 FName 打印名字与值）
python -I tools/5.8/attr2.py 0x<exe_base> <pid> 0x<component_hex>

# 一次性核对组件真值 / pawn 影子 / last 数组 / 每帧快照全局
python -I tools/5.8/verify10.py 0x<exe_base> <pid> 0x<pawn_hex> 0x<mod_base>

# 解析崩溃转储
python -I tools/5.8/mdmp.py "%LOCALAPPDATA%\WickedIsland\Saved\Crashes\UECC-*\UEMinidump.dmp"
```

取 base / pid / pawn / mod base 的方法见 `tools/README.md` 与 `VALIDATION.md`。

## 关键结构（UE 5.8.4）

| 项目 | 偏移 |
|---|---|
| `FUObjectItem` 对象指针 | `item+0x08`，步长 `0x18` |
| `FChunkedFixedUObjectArray` | `Objects+0x00` / `NumElements+0x08` / `NumChunks+0x10` |
| `UObject` | vtable `+0x00` / ObjectFlags `+0x08` / InternalIndex `+0x0C` / Class `+0x10` / Name `+0x18` / Outer `+0x20` |
| `UStruct` | SuperStruct `+0x40` / Children `+0x48` / ChildProperties `+0x50` |
| `FField` | Next `+0x18` / NamePrivate `+0x20` / Offset_Internal `+0x44` |
| `UClass::ClassDefaultObject` | **`+0x118`**（5.6 是 `+0x110`） |
| `UObject::ProcessEvent` vtable 槽 | `+0x250` |
