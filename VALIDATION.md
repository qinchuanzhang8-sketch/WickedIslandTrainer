# v1.2.1 / 26.11.22 验证记录

更新时间：2026-12-15。

## 文件与版本

- 新版游戏已安装到用户指定目录；旧版完整保存在同级 `- backup before 26.11.22` 目录。
- 新版主程序 SHA-256：`b179df48cc45202696b0b75c1b2010dc3b12249902edc0db4ede5420e5b41ca9`。
- 原版 v1.1.0 DLL SHA-256：`3db6ee9212be653957a1ba7c503c2bf4cd148901a0f8019b854b215a3fff02ea`。
- v1.2.1 兼容 DLL SHA-256：`fbfcb42d5362de77e6172c23fbbd95fb33609729277bbb462cf156b8c494b8aa`。
- 最终安装 ZIP SHA-256：`0938e27677f199c30604cea87e0e8d03f2407d27793efbdfc16e1878339116d6`。
- 发布包只包含 7 个用户文件，不含日志、`.new`、自检项或作者本机锁定设置。

## 引擎兼容

以下 RVA 通过独立函数签名匹配，24 个实际引用点全部更新：

- `ProcessEvent`: `0x1619690 -> 0x160D1D0`
- 对象查找函数: `0x16159B0 -> 0x16094F0`
- `FName::ToString`: `0x13FADB0 -> 0x13EF820`
- 引擎全局指针: `0x9DFE610 -> 0x9C17610`
- `GUObjectArray`: `0xA0BB550 -> 0x9EC9CD0`

## 物品完整性与翻译

- 通过只读 `ReadProcessMemory` 导出真实 `DT_Items`：**329 行**，不是根据旧列表猜测的数量。
- 更新翻译表后与游戏行表再次比对：未翻译项 `[]`，过期翻译项 `[]`。
- 新增 `Equipment_Horns6` / `Crescent Horns`，中文为“新月角饰”，已补拼音和描述。
- `Weapon_BronzeShortBow` 在新版改名为 `Weapon_Bronzeshortbow`，已兼容。
- 329 行全部核对不代表 329 个物品都逐一执行过刷取；代表性实际刷取见下节。

## 崩溃修复与实际游戏测试

v1.2.0 曾把 `TryAddItemNoEvent` 调到 `RadialForceComponent`，导致游戏崩溃。
通过 UE `FProperty` 反射和实际角色内存双重确认：

- `RadialForce`: `0xEF8`（旧版错误地把它当背包）。
- `InventoryContainer`: **`0xF30`**，实例类为 `BP_ContainerComponent_C`，拥有 `TryAddItemNoEvent`。
- `SurvivalComponent`: **`0xEC0`**；旧值 `0xE88` 在新版是另一个组件。

v1.2.1 精确修改 1 处背包读取指令和 2 处人物组件读取指令，没有批量替换相同数值的栈偏移。

最终 v1.2.1 游戏日志 `wicked_mod_log.txt` 留有以下成功记录：

- `=== Wicked Island Chinese Mod v1.2.1 ===`
- `[cn] loaded 329 Chinese item entries`
- `[db] built 329 items (incl. CN merged)`
- `[creatures] built 29 creature classes`
- `[spawn] 'Component_Silk' x1 ok (+1)`
- `[spawn-creature] 'BP_UAI_Customized_Human_Female_C' x1 ok`
- `[spawn-creature] 'BP_UAI_Customized_Slave_C' x1 ok`
- `[spawn-creature] 'BP_UAI_Minotaur_C' x1 ok`

测试后未新增崩溃报告，游戏仍正常响应；Insert 菜单也实际打开并调整过大小。
最终 v1.2.1 ZIP 再次解压覆盖安装后，独立启动日志确认 v1.2.1、329 项物品和 29 种生物加载成功，
Insert 菜单实际打开并关闭。ZIP 通过 CRC、UTF-8 文件名和 DLL 哈希校验。

## 验证范围说明

- 已确认 329 个游戏物品行全部存在且全部有中文；没有逐个执行 329 次刷取。
- 已用普通材料 `Component_Silk` 验证修复后的真实背包刷取路径。
- 已验证三种生物生成；没有逐一验证全部 29 种生物。
- 新月角饰的真实行、英文名、描述和中文映射已核验，但未单独记录一次它的刷取日志。
- 人物组件地址及锁定设置已核对；本记录不宣称所有人物滑块和锁定组合都逐项覆盖。


---

# v1.2.4 / 26.12.20 验证记录

更新时间：2026-12-22。游戏 `WickedIsland-Win64-Shipping.exe` SHA-256
`d586ab7375f1eef38c5e8c9fc2893d78415084399df178a6ce1acbd9fab1ee8`，`++UE5+Release-5.8-CL-58902052`。
v1.2.4 兼容 DLL SHA-256 `8103e34d474cbd0c2370554d411f281062414862b4aaf5b10cfddc7818727b702`，1,128,448 字节。

## 引擎兼容（运行时验证）

- `UObject::ProcessEvent` = `0x167FAE0`（虚表槽 `+0x250`）
- `UObject::FindFunctionChecked` = `0x167AF60`
- `FName::ToString` = `0x14BAF90`，**不直接调用**：5.8 语义改为替换 `FString`，原调用方缓冲区不再被填充。改用自写 shim。
- `GWorld` = `0xA8E29F0`；`GUObjectArray` = `0xA85FDC0`；`FNamePool` = `0xA791DC0`
- `UClass::ClassDefaultObject`：`+0x110 → +0x118`

## 崩溃修复

v1.2.2 的崩溃栈恒定在 `+0x15B9723` 一带，minidump 显示 `mov ecx,[rax+0xC]`、`rax=-1`。
定位到 mod 自身每帧函数 `0x1FD10` 在 `0x20023` 处调用
`ProcessEvent(GE_CDO, ApplyGameplayEffect, Effect_WellRested)`，参数按 5.6 的
`FGameplayEffectSpec` 布局构造；5.8 从中读到 -1 索引导致 AV。
v1.2.3 起把 `0x20023` 改为直接跳到 `0x20153`，跳过整个 GE 应用段。
实测 v1.2.3 / v1.2.4 均连续运行 11 分钟与 5 分钟以上无崩溃。

## 属性真值定位

`pawn+0x6F0 == BP_AttributesComponent_C`（两次独立进程实测指针完全一致）。
组件属性数组：`BaseAttributes 0xC8`、`PlayerAttributes 0xD8`、`EquipmentAttributes 0xE8`、
`EffectAttributes 0xF8`、`SelectedItemAttributes 0x108`、`CalculatedAttributes 0x118`、
`SmartCalculatedAttributes 0x158`。TArray 头 `{Data+0x00, Num+0x08, Max+0x0C}`，
元素步长 `0x18`，元素 `{FName Name 8B; float Value +0x08; 4B pad}`。

`BaseAttributes` 有效项：[0] MaxHealth、[1] MaxEnergy、[2] Damage、[5] MaxWeight、
[20] Level、[21] HarvestRate、**[22] Base.Hunger**、[23] InventorySlots。
`[22]` 连续 4 次采样均为 `EasyRPG.Attributes.Base.Hunger`，索引稳定，值随时间下降。

旧 pawn 字段（`0xAE0/0xAE8/0x708/0x710/0x1388/0x1390/0x13A0/0x13A8/0x1220/0x1228`）
全部是 double 且恒为默认值，游戏不再更新——这就是"锁没用、上限没用、滑块没用"的根因。
例外：`pawn+0x13B8` 是真实「已休息」值（实测 78.68，与 HUD 81 同步下降），v1.2.4 尚未接入面板。

26.12.20 **没有** Thirst / Water / Oxygen 属性（全属性表扫描零命中），HUD 只有饱腹感与已休息。

## 双向同步器实测

- 首次运行：`Base[22]=31/33` → `pawn+0x1388` 被写成同值 → 每帧快照 `0x10A118` 同步 → 面板显示真值。
- 外部写 `pawn+0x1388 = 60`：组件 `Base[22]` 变为 `60.0`，3 秒后为 `59.0`（游戏开始消耗），
  HUD 截图确认「饱腹感 59/100」。
- 外部写 `pawn+0xAE0 = 200`：组件 `Base[0]` 变为 `200.0` 并稳定，HUD 截图确认「生命 183/200」。
- `Base[1]=235` → shadow `0x710=235`，HUD 确认「体力 250/250」。
- 物品库 329 项、Insert 呼出面板正常。

## 尚未完成

1. 面板滑块的拖动结果不回写（旧版 UI 问题），改值需用锁复选框或设置页输入框。
2. 「已休息」未接入面板。
3. `CalculatedAttributes` 在上限写入后需蓝图事件触发才重算，部分派生值滞后。
4. 未能在 26.11.22 环境下对比滑块历史行为。
