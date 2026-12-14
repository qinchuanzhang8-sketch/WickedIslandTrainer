# v1.2.0 / 26.11.22 验证记录

更新时间：2026-12-14。

## 已完成并留证

- 新版游戏已安装到用户指定目录；旧版完整保存在同级 `- backup before 26.11.22` 目录。
- 新版主程序 SHA-256：`b179df48cc45202696b0b75c1b2010dc3b12249902edc0db4ede5420e5b41ca9`。
- 原版 v1.1.0 DLL SHA-256：`3db6ee9212be653957a1ba7c503c2bf4cd148901a0f8019b854b215a3fff02ea`。
- 兼容 DLL SHA-256：`eb45b58c774b08a94f44bef2da4f4b58195a071368098b07252bd6188371b492`。
- 候选 ZIP SHA-256：`a4bd38345f81231b7c57a9da2cb2ba4f22819710e100a5ef271d7e3a83795307`。
- 兼容构建重复执行得到完全相同的 DLL；7 个 ZIP 条目通过 CRC、UTF-8 文件名和解压后哈希校验。
- 7 个 Python 工具全部通过语法编译检查；发布包不含日志、`.new`、自检项或个人锁定设置。
- 五组版本相关 RVA 均通过独立函数签名匹配，24 个实际引用点全部更新：
  - `ProcessEvent`: `0x1619690 -> 0x160D1D0`
  - 对象查找函数: `0x16159B0 -> 0x16094F0`
  - `FName::ToString`: `0x13FADB0 -> 0x13EF820`
  - 引擎全局指针: `0x9DFE610 -> 0x9C17610`
  - `GUObjectArray`: `0xA0BB550 -> 0x9EC9CD0`
- 游戏运行日志确认：`Wicked Island Chinese Mod v1.2.0`、新版 `ProcessEvent` 挂钩地址、
  D3D11/ImGui 初始化、Insert 热键注册均成功。
- 运行时日志确认：`[db] built 329 items`、`[creatures] built 29 creature classes`。
- 通过只读 `ReadProcessMemory` 导出真实 `DT_Items`：329 行。
- 新增物品 `Equipment_Horns6`，英文名称 `Crescent Horns`，已翻译为“新月角饰”并补描述。
- `Weapon_BronzeShortBow` 在新版改名为 `Weapon_Bronzeshortbow`，已兼容大小写变化。
- 更新翻译表后再次与游戏行表比对：未翻译项 `[]`，过期翻译项 `[]`。

## 遇到并已排除的问题

第一次启动仍加载了旧 DLL：启动器没有应用 `wickedmod.dll.new`，日志中可见旧版本号和旧
`ProcessEvent` 地址，导致旧偏移崩溃。完全退出进程后直接替换 `wickedmod.dll` 后，v1.2.0
正常加载。发布说明已要求先退出游戏和启动器，再直接覆盖 DLL。

## 尚未完成，不能算作通过

- 通过实际画面按 Insert 打开/关闭菜单。
- 进入存档后刷取旧物品和“新月角饰”，核对背包数量。
- 进入存档后实测生命/体力/饱食/水分/氧气、负重、疲劳及锁定功能。
- 实测普通生物和两个 GuardianStatue 类生成。
- 从最终发布 ZIP 做一次干净覆盖安装并复测。

原因：桌面自动化宿主在截图时报告 `CLEANUP_UNCONFIRMED` 并锁定后续控制；未使用其他全局
输入手段绕过。自带 `self_test` 也需要已进入存档的玩家对象，主菜单下不会执行。

因此当前文件是本地发布候选，不应把上述未测项目写成“全部实测通过”。恢复桌面控制后，
先完成这些项目，再推送仓库和更新抖音评论。
