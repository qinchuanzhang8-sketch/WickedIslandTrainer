# 源码范围说明

本仓库公开了本次 v1.2.1 更新实际使用的全部兼容补丁配置、构建脚本、物品数据和逆向分析工具。
但必须明确：**原始作者的完整 C++ 工程并未公开，本版不是从完整 C++ 源码重新编译的 DLL。**

## 本版实现方式

- 以仓库原有 v1.1.0 `wickedmod.dll` 为基线。
- 用函数签名匹配确认新版 UE 引擎函数和全局地址。
- 用 UE `FProperty` 反射与实际角色内存确认组件偏移。
- 由 `tools/build_compat.py` 按 `compat/26.11.22.json` 做等长、可复现的二进制兼容补丁。
- 由 `tools/build_package.py` 生成用户安装 ZIP。

因此，`tools/`、`compat/`、`data/` 是本版更新的源码与数据源；`wickedmod.dll` 是补丁后的成品。
本仓库不包含虚假的“完整 C++ 重建源码”。

## 可复现构建

详细命令见 [tools/README.md](tools/README.md)。

1. 从原 v1.1.0 安装包取得未修改的 `wickedmod.dll`。
2. 确认新版游戏和原始 DLL 的 SHA-256 与兼容配置一致。
3. 运行 `build_compat.py`，得到 v1.2.1 DLL。
4. 运行 `build_package.py`，得到包含 7 个文件的安装 ZIP。

脚本会校验哈希、每个补丁点的数量和 ZIP 内容；未知版本不能静默套用。

## 组件偏移证据

- `InventoryContainer`: `0xF30`；旧 `0xEF8` 在新版为 `RadialForce`。
- `SurvivalComponent`: `0xEC0`；旧 `0xE88` 在新版为其他组件。
- `TryAddItemNoEvent` 属于 `BP_ContainerComponent_C`。

分析工具包括 `inspect_player_cdo.py`、`inspect_class_properties.py` 和
`inspect_player_components.py`，只读游戏内存，不写游戏数据。
