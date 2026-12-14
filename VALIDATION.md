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
