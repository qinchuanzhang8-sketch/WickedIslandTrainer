# 兼容构建与诊断工具

这些工具对应 `compat/26.11.22.json`。发布包使用者不需要运行它们。

## 构建兼容 DLL

```bash
python -I tools/build_compat.py compat/26.11.22.json /path/to/original/v1.1.0/wickedmod.dll build/wickedmod.dll --game "/path/to/WickedIsland-Win64-Shipping.exe"
```

脚本会验证原版 DLL 和新版游戏 SHA-256、每个旧 RVA 的引用点数量，然后生成等长补丁 DLL。
不要在哈希不匹配的游戏版本上强行使用本配置。

## 构建用户 ZIP

```bash
python -I tools/build_package.py build/wickedmod.dll /path/to/WickedLauncher.exe "荒岛修改器_WickedIsland_v1.2.1.zip"
```

只打包 7 个用户文件，校验物品数量、默认锁定设置、ZIP CRC 和文件名，排除本机日志与 `.new` 临时文件。

## 导出游戏物品表

先启动游戏和 v1.2.1，等日志出现 `[db] built 329 items`，然后使用 64 位 Python：

```bash
python -I tools/dump_dt_items.py data/cn_items.json build/new_dt_items.json
```

工具只调用 `ReadProcessMemory`，不写游戏内存。输出包括真实行名、未翻译项和过期翻译项；
新增项还附带英文名称/描述解析结果。

## 后续版本定位 RVA

`match_ue_function.py`、`find_rip_xrefs.py`、`scan_embedded_rvas.py` 和 `disasm_pe.py`
用于函数签名匹配、RIP 相对引用定位、扫描嵌入地址及反汇编。依赖：

```bash
python -m pip install -r tools/requirements.txt
```

每次更新必须记录匹配证据，不能仅按文件大小或地址差猜偏移。

## 角色组件与属性分析

```bash
python -I tools/inspect_player_cdo.py build/player_cdo.json
python -I tools/inspect_class_properties.py 0x<class-address> --child-offset 0x50
python -I tools/inspect_player_components.py build/player_components.json
```

- `inspect_player_cdo.py`：扫描 `BP_Character_Player_C`、组件模板和 `TryAddItemNoEvent`。
- `inspect_class_properties.py`：读取 `FProperty` 链；名称在属性 `+0x20`、下一项在 `+0x18`、实例偏移在 `+0x44`。
- `inspect_player_components.py`：有活动玩家时核对真实组件指针、名称和类。

源码范围说明见仓库根目录 `SOURCE_NOTES.md`。
