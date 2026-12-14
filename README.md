# 荒岛修改器 — WickedIslandTrainer v1.2.1

适配：**Wicked Island 26.11.22（UE 5.6.1 / CL-44394996）**。

中文内置修改器：**329 件物品全中文翻译**、分类筛选并直接刷入背包；可修改人物数据
（含疲劳/休息与饱腹系统）；可生成 **29 种生物**。进入游戏后按 **Insert** 呼出菜单。

> 不要与旧版游戏混用。旧版 v1.1.0 对应 26.06.26，本版对应 26.11.22。

## 本版更新

- 更新新版 `ProcessEvent`、对象查找、`FName::ToString`、引擎全局指针和 `GUObjectArray`。
- 修复新版刷物崩溃：背包组件由旧 `0xEF8` 修正为 `InventoryContainer 0xF30`。
- 修复人物组件定位：`SurvivalComponent` 由旧 `0xE88` 修正为 `0xEC0`。
- 已实测普通物品刷入背包及三种生物生成；详细范围见验证记录。
- 物品库由 328 增至 **329**，新增 **新月角饰**（`Crescent Horns` / `Equipment_Horns6`）。
- 兼容短弓行名变化：`Weapon_BronzeShortBow → Weapon_Bronzeshortbow`。
- 生物枚举由 27 增至 **29**，包含 `BP_GuardianStatue` 和 `BP_GuardianStatue_Boss`。
- 仓库新增可复现兼容配置、构建脚本和只读物品表导出工具，不再只保存成品 ZIP。

验证范围及尚未完成的交互项目见 [VALIDATION.md](VALIDATION.md)。未完成项目不会标记为通过。

## 功能一览

### 一、物品刷取（329 项全中文）

1. 中文 / 拼音 / 英文 / ID 四种搜索方式，例如 `木材` / `mucai` / `wood`。
2. 15 类分类按钮：材料、食物、药水、防具、饰品、武器、弹药、工具、种植、驯养、
   战利品、繁衍、钥匙、其它等，每个按钮显示该类数量。
3. 自定数量 1-9999、快速 x10 / x100、双击立即刷取。
4. 悬停查看中文物品描述；收藏后自动置顶并保存。

### 二、刷怪（29 种）

狼、熊、野猪、鹿、狼人、熊人、野猪人、萨提尔、巨魔、食人魔、牛头人、翼龙、龙、梦魇、
收割者、大恶魔、吸血鬼、人类 NPC、野人、奴隶等；新版另枚举两个 GuardianStatue 类。
数量可设 1-20，生成在角色身旁。大型生物需要足够空间。

### 三、人物数据（实时修改与锁定）

- 生命 / 体力 / 饱食 / 水分 / 氧气：滑块修改、一键回满、持续锁定。
- 疲劳值：0 = 精力充沛，100 = 极度困倦；可清零、清除疲惫状态、保持精力充沛。
- 最大生命值 / 最大能量 / 最大饱腹 / 最大水分 / 最大氧气。
- 饱腹与水分消耗速度（0 = 不消耗），生命与能量回复速度。
- 负重上限最高 5000 并锁定。
- 一键满状态、全部锁定、解除全部锁定。

## 安装与使用

1. **完全退出游戏和旧启动器。**
2. 把压缩包内全部文件解压到 `WickedIsland\Binaries\Win64\`，覆盖旧文件。
3. 双击 **“启动游戏（带修改器）.exe”**。直接启动游戏本体不会加载修改器。
4. 进入游戏后按 **Insert** 呼出/关闭面板。

更新时请先关闭所有相关进程，再直接覆盖 `wickedmod.dll`，不要留下旧 DLL 后继续运行。
建议保持“无边框窗口”或“窗口化”，使用前手动备份存档。

## 下载

**v1.2.1 安装包直链：**

https://raw.githubusercontent.com/qinchuanzhang8-sketch/WickedIslandTrainer/main/荒岛修改器_WickedIsland_v1.2.1.zip

**完整仓库源码 ZIP 直链：**

https://github.com/qinchuanzhang8-sketch/WickedIslandTrainer/archive/refs/heads/main.zip

安装包解压到 `WickedIsland\Binaries\Win64\`，然后用“启动游戏（带修改器）.exe”启动。
源码范围与原始 C++ 工程缺失情况见 [SOURCE_NOTES.md](SOURCE_NOTES.md)。

## 注意事项

1. 修改器只改内存数据，不修改游戏本体；刷取物品会写入当前背包，使用前建议备份存档。
2. 背包满时刷取会失败；锁定状态保存在 `mod_settings.json`。
3. 面板打开时游戏自动暂停，关闭面板恢复。
4. 排查问题请查看 `Binaries\Win64\wicked_mod_log.txt`。
5. 发布包默认关闭全部锁定，不包含作者本机个人设置或日志。

## 从源码/兼容配置构建

见 [tools/README.md](tools/README.md) 和 [compat/26.11.22.json](compat/26.11.22.json)。
构建脚本会校验游戏与旧 DLL 的 SHA-256，不允许在未知版本上静默套用偏移。

## 支持作者

制作不易，如果用得开心，欢迎支持一下 Thanks♪(･ω･)ﾉ

见仓库内 **“支持一下吧，拜托拜托Thanks♪(･ω･)ﾉ.png”**。
