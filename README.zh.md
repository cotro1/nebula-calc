# ✦ NEBULA CALC

一个“卷画面”的终端计算器：真彩色渐变横幅、圆角面板、实时结果、历史记录、记忆键、度数/弧度切换、盲文点阵函数图像、剪贴板与跨会话历史，全部在一个纯 Python 单文件里。

Windows · Linux · macOS · Android（Termux）通用，源码零第三方依赖。

[**English**](README.md) · 简体中文 · 界面支持 `--lang en` 切换为全英文

```
                            ██████╗ █████╗ ██╗      ██████╗
                           ██╔════╝██╔══██╗██║     ██╔════╝
                           ██║     ███████║██║     ██║
                           ██║     ██╔══██║██║     ██║
                           ╚██████╗██║  ██║███████╗╚██████╗
                            ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝
                 p r e c i s i o n   ·   t e r m i n a l   ·   c a l c

╭───────────────────────────────────── EXPRESSION ─────────────────────────────────────╮
│                                                                       DEG · M 12.5   │
│  √(16)+sin(30)×2^3−1▏                                                                │
│                                                                                 = 7  │
│                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────╯

╭────────────────────────────────────── HISTORY ───────────────────────────────────────╮
│    1 1÷3                                                           = 0.333333333333  │
│    2 sin(π÷2)                                                                   = 1  │
│    3 2^10                                                                   = 1,024  │
│    4 (12+8)×3                                                                  = 60  │
│                                                                           4 条记录   │
╰──────────────────────────────────────────────────────────────────────────────────────╯

                       Enter 计算 · ↑↓ 历史 · Tab 补全 · ^V 粘贴 · Esc 清空
          F1 帮助 · F2 角度 · F3 记忆+ · F4 记忆取 · F5 复制 · ^L 清空 · ^C 退出
```

> 实际运行时是 24-bit 真彩色：标题从青到紫再到粉的渐变会有一道入场流光，运算符着色，输入光标是发光的方块。

## 快速开始

需要 Python 3.10+（无第三方依赖）。

```bash
# 直接启动界面
python calculator.py

# 英文界面
python calculator.py --lang en

# Windows 也可以双击
run-calculator.bat        # 中文界面
run-calculator-en.bat     # 英文界面

# 不读写历史会话（适合临时算一笔）
python calculator.py --no-save
```

Linux / macOS 一键安装，只装到 `$HOME`，不需要 sudo：

```bash
./install.sh              # 装到 ~/.local/share/nebula-calc，并在 ~/.local/bin 生成启动器
nebula-calc               # 中文界面
nebula-calc-en            # 英文界面
./install.sh --uninstall  # 卸载
```

Android 在 Termux 里装，启动器写进 `$PREFIX/bin`：

```bash
pkg install python git && sh install-termux.sh
nebula-calc
```

复制粘贴要靠系统里的剪贴板工具；缺省时程序照常可用，只是 `^V` 粘贴和 F5 复制失效。X11 装 `xclip` 或 `xsel`，Wayland 装 `wl-clipboard`，macOS 自带 `pbcopy`/`pbpaste`，Android 用 `termux-api`。

只想算一笔：

```bash
python calculator.py "2*(3+4)"
python calculator.py --rad "sin(pi/2)"
python calculator.py --demo          # 打印一帧静态预览
```

跑测试：

```bash
python -m unittest -v
```

交互模式会自动记住最近 100 条历史、记忆值、DEG/RAD 模式，以及当前绘图函数和缩放范围，退出后下次打开仍在。Windows 保存在 `%APPDATA%\NebulaCalc\session.json`，Linux/macOS 保存在 `$XDG_STATE_HOME/nebula-calc/session.json` 或 `~/.local/state/nebula-calc/session.json`；加 `--no-save` 可完全关闭持久化。

## 操作

| 按键 | 作用 |
| --- | --- |
| `Enter` | 计算并写入历史 |
| `↑` / `↓` | 翻历史表达式 |
| `Tab` | 补全函数 / 常量 |
| `F1` | 帮助面板 |
| `F2` | 切换 DEG / RAD |
| `F3` / `F4` | 记忆加 / 记忆取 |
| `F5` | 复制当前结果 / 当前 `f(x)` 到剪贴板 |
| `F6` | 在计算模式与函数图像模式之间切换 |
| `PgUp` / `PgDn` | 图像模式下缩小 / 放大 x 轴范围 |
| `Ctrl+V` | 从剪贴板粘贴表达式 |
| `←` `→` `Home` `End` | 移动光标 |
| `^A` `^E` `^U` `^K` `^W` | 行首 / 行尾 / 删到行首 / 删到行尾 / 删词 |
| `^L` | 清空历史 |
| `Esc` | 清空输入 / 关闭帮助 |
| `^C` | 退出 |

## 函数图像

按 `F6` 进入绘图模式。输入框里的表达式会作为 `f(x)` 实时绘制；按 `Enter` 固定当前函数并清空输入，`Esc` 取消正在编辑的函数，`F6` 返回计算模式。

```text
╭─────────────────────────────── GRAPH · f(x) ───────────────────────────────╮
│       ⣀⡠⠤⠤⠤⢄⣀                        ⡇     ⣀⡠⠤⠤⠤⣀⡀                         │
│    ⢀⠔⠊      ⠈⠑⠤⡀                     ⡇  ⡠⠔⠊      ⠈⠒⢤                       │
│  ⡠⠒⠁           ⠈⠢⡄                   ⡇⡠⠊⠁           ⠑⠢⡀                    │
│ ⠒⠓⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠚⠲⣒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⡲⡟⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠛⠲⡒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⢒⠖ │
│                    ⠈⠢⢄           ⢀⡠⠊ ⡇                  ⠘⠢⡀           ⢀⠤⠊  │
│                       ⠓⠤⡀      ⡠⠔⠊   ⡇                    ⠈⠒⢄⡀      ⡠⠔⠁    │
│ x −360 … 360    y −1.16 … 1.16                                             │
╰────────────────────────────────────────────────────────────────────────────╯
```

- 用盲文点阵绘制，每个字符格含 2×4 个点，在普通终端里也能得到细腻的曲线。
- 自动选择 x 轴范围：普通函数为 `[-10, 10]`；DEG 模式下的三角函数为 `[-360, 360]`，RAD 模式为 `[-2π, 2π]`。
- y 轴按采样自动缩放，并裁掉 2% / 98% 之外的极点，所以 `1/x`、`tan(x)` 这类函数不会被无穷大压扁。
- `PgUp` / `PgDn` 围绕视图中心缩放；用命令可以精确控制范围。
- 无定义点会断开曲线；语法错误、未知函数等会直接显示在图像面板里。
- 只有绘图模式提供变量 `x`，普通计算里输入 `x` 会提示未知名称。角度模式同样作用于 `sin/cos/tan`。

绘图命令：

```text
:plot sin(x)     切到绘图模式并绘制 f(x)
:range -5 5      固定 x 轴范围（会关闭自动范围）
:resetgraph      恢复自动 x 轴范围
:calc            返回普通计算模式
```

## 支持的写法

- 四则运算：`+ - * / // % **`，也认 `× ÷ − ^ ⋅ ·`
- 隐式乘法：`2(3+4)`、`2pi`、`2pi2`、`(1+2)(3+4)`、`sin(30)cos(60)`
- 科学计数：`1e3`、`2.5E-4`
- 阶乘：`5!`（非负整数）
- 根号/立方根：`√(16)`、`∛(27)`、`root(16,4)`
- 常量：`pi` `e` `tau` `phi` `ans` `m` `inf`；绘图模式下额外提供变量 `x`
- 函数：`sqrt cbrt root abs sign ln log log2 log10 log1p exp expm1 sin cos tan sec csc cot asin acos atan atan2 sinh cosh tanh asinh acosh atanh floor ceil trunc round fact ncr comb npr perm gcd lcm hypot mod clamp lerp degrees radians gamma lgamma erf erfc min max`
- `log(x)` 以 10 为底，`log(x, b)` 可指定底数；`ncr/npr` 是组合/排列
- 角度模式默认 **DEG**（`sin(30) = 0.5`），按 `F2` 切到 RAD；`degrees/radians` 始终做纯单位换算，不受模式影响
- `log2(8)`、`log10(1000)`、`atan2(1,1)` 这类“函数名以数字结尾”的写法不再被误拆成乘法
- 多打或少打右括号会尽量补齐；多余右括号会给出语法提示

命令行：

```
:deg  :rad       切换角度
:clear           清空历史
:mc  :m+  :m-    记忆清空 / 加 / 减
:plot [f(x)]     切到绘图模式，可同时指定函数
:range MIN MAX   固定绘图 x 轴范围
:resetgraph      恢复自动 x 轴范围
:calc            返回计算模式
:help            打开帮助
:quit            退出
```

## 换算

三个命令，省掉平时要手算或另开网页的事：

```text
:unit 10 km mi      → 10 km = 6.21371192237 mi
:unit 100 c f       → 100 c = 212 f
:unit 10 公里 英里   → 10 公里 = 6.21371192237 英里
:frac 0.75          → 0.75 = 3/4
:frac 22/7          → 3.14285714286 = 22/7 = 3 1/7
:sci 123456         → 123,456 = 1.23456 × 10^5
:sci 0.00042        → 0.00042 = 4.2 × 10^-4
```

- **`:unit`** 给「数值 原单位 目标单位」。`10km mi`、`10 km to mi`、`10 km -> mi` 都认；数值可以是任意表达式（`:unit 2*5 km mi`）。中文单位名直接可用：公里、英里、摄氏度、亩、大卡、马力……
- **类别**：长度、质量、时间、面积、体积、速度、数据量、角度、压力、能量、功率、温度。温度走偏移换算（C/F/K），其余按基准单位的倍数换算；跨类别会明确报错，不会给一个莫名其妙的数。
- **`:frac`** 用不超过 10⁶ 的分母逼近，能读时再给带分数；真的无理数会标 `≈`——`π` 不会被硬说成 `3126535/995207`。
- **`:sci`** 统一成 `m × 10^n`。整数逐位保留、不走浮点，所以 `10^30` 就是 `1 × 10^30`，30 位大数一位不丢。
- 换算结果会写进 `ans` 和历史，`:unit 10 km mi` 之后接 `ans*2` 可以直接算。

## 隐藏彩蛋

在输入框输入 `+-*/` 并按 `Enter`：

- 三个完全不同的复杂法阵逐个单独出现，绘制过程中不显示任何提示文字；
- 随后绘出红色六芒星，巴风特羊头在星阵中央降临，并按终端大小等比缩放；
- 封印完成后，红色乱码 / `ERROR` 背景铺满界面，巨大的全视之眼在噪点中睁开；
- 标题变成“全视之眼 / THE ALL-SEEING EYE”，界面所有字符转为随机闪烁的红色，背景持续出现乱码噪点。
- 在彩蛋状态下再输入 `666` 并按 `Enter`，会缓慢播放九层《地狱之诗》，背景转为深红色；播放中任意键跳过，结尾展示巴风特羊头。

```
                    :---=-***-=---:
                 -=--    +*+*+    :-=-
               ==:      +*+++*+      :==
              += -:    +*+= =+*+    -- :*
             +    :- :**+=   =+*+  -:    +:
            +   :-: ==*+=     =+*=:  -:   +
           -=  ::  :=++=:+---+:=+**=  ::  =-
          :#: --  :**+  +====:+:=**==  -  :+
           *-  - :=++:  +- - :*:  +**: -  -+
            +  ::*++  -- ----- ::  ++*::  +:
            == :*++  :           -  ++*= ==
             =++****=================+*+++
              =+-----------------------*=
                =--     ::          -=-
                  :-=---:  -  ----=-:
                        ---=---
```

彩蛋只改变当前运行中的会话；退出并重新启动计算器后，一切都会恢复成 NEBULA CALC。法阵与《地狱之诗》动画播放中按任意键可以直接跳过。

### 金色十字架

在输入框输入 `god`（大小写均可）并按 `Enter`：

- 近黑的深金底色上，一个由两根长方体拼成的拉丁十字架旋转登场；
- 是真正的 3D：表面点云 + z-buffer + 头灯/主光双层光照 + 高光，边缘做倒角、外围带光晕，正面、侧面、横臂与顶面各自分明；
- 英文界面（`--lang en`）下标题为 `K I N G D O M   C O M E`；
- 任意键返回计算器，状态不写入会话文件。

### 550W · MOSS 终端

在输入框输入 `550w`（大小写均可）并按 `Enter`：

- 先播放一段假服务器连接动画，例如 `正在连接服务器 0%········`，进度条、握手状态和 `MOSS-550W` 目标会一起推进；
- 连接成功后，标题替换为 `550W` 的字符画，表达式输入框变成 `TERMINAL · MOSS 550W`，历史框完全移除；
- 终端会从深色背景中随机输出一句 MOSS 台词，例如“希望是像钻石一样珍贵的东西。”或“跨过晨昏线，便是永夜。”；
- 所有台词都去掉了原列表末尾的 `BaiduBaidu` / `BaiduBaidu+1` 水印；
- 未提权时可以直接打字和 MOSS 对话：配置 API key（`ai key ...`）后，普通文字会发给任意 OpenAI 兼容端点，回答逐行浮现；没配 key 时只提示一句怎么配置，不再弹「权限不足」；
- 这个状态不会写入会话文件：按 `^C` 退出程序并重新启动后，普通计算器、历史框和原来的标题都会恢复。

### NASA · 轨道访问门户

在输入框输入 `nasa`（大小写均可）并按 `Enter`：

- 先打开一片闪烁星空的 NASA 访问门户：NASA 字符画、任务操作员卡片和掩码访问码输入框，访问码为 `nasa`；
- 输错会显示 `ACCESS DENIED · CODE NOT RECOGNIZED` 并留在门户；按 `Esc` 返回计算器，按 `^C` 退出；
- 认证成功后播放一段短促的授权过渡，进入接近可视化的 `LEO MISSION CONTROL`：动态轨道视窗（地球、多条嵌套轨道、沿各自轨道缓慢漂移的卫星、星空），实时高度/速度/信号/过境进度/倾角/太阳能电流仪表，S 波段信号瀑布，以及地面站、AOS/LOS 数据和一条状态信息；
- 状态只保存在内存里：按 `^C` 退出并重启后恢复普通计算器。

### A股行情终端

在输入框输入 `stock`（也支持 `a股`、`股市`，大小写均可）并按 `Enter`：

- 顶部是四个指数（上证 / 深证 / 创业板 / 恒指），数值每帧轻微波动；窄终端自动折成两行两列；
- 自选股列表显示代码、名称、现价、涨跌幅、涨跌额、成交量与分时火花线，**红涨绿跌**并配 `▲▼` 箭头，选中行整行高亮；
- 下方是滚动快讯、韭菜指数（贪婪 / 观望 / 恐慌）、板块热度（两列并排）和涨跌家数比例条；
- `↑↓` 选股，`←→` 翻页，`Enter` 进详情，`Esc` 返回列表 / 再按退出；
- 详情页是面积图分时走势、五档买卖盘（含挂单量条）、今日最高最低、振幅、成交量、换手率与市盈率；
- 所有行情都是**模拟数据**，界面顶部标注了「模拟行情 · 非实时数据」，不联网、不读写任何文件。

## 一些实现细节

- **安全的表达式求值**：不用 `eval`，走 `ast` 白名单，只允许数字、常量、函数调用和基本运算。
- **解析器容错**：隐式乘法不会拆坏 `log2/log10/atan2`，科学计数 `1e3` 不会被当成隐式乘法；类型错误会变成友好的 `CalcError`，不会把整个界面打崩。
- **函数图像**：同一个 AST 只解析一次，再对上百个采样点复用求值；盲文画布把曲线、坐标轴和断点分别合成为 2×4 点阵，自动 y 缩放时用分位数避开极点。
- **实时绘图**：边输入边重绘，`F6` 一键切换模式；绘图状态与范围和普通计算状态一起持久化，窗口缩放时自动重排。
- **满屏深海色画布**：24-bit 真彩色背景铺满整个终端，不依赖主题；窗口再大也不会露出白底。
- **宽字符感知**：所有居中和补位都按东亚字宽计算，中英混排不会把边框撑歪。
- **自适应布局**：窗口较矮时自动收成紧凑标题、减少历史行并合并快捷键提示；帮助面板也会随宽度截断；终端缩放后界面会自动重排。整块界面水平、垂直居中，奇偶列也做了对齐修正。
- **面板标题居中**：EXPRESSION / HISTORY / 帮助 的标题固定在边框正中央，两侧虚线对称；角度/记忆状态移入输入框，记录数放在历史框底部。
- **ANSI 安全对齐**：先算可见宽度再染色，不会因为转义序列把边框挤开。
- **友好错误**：`除以零`、`数学域错误`、`语法错误，检查括号与运算符` 等直接显示在结果行。
- **实时结果**：边输入边显示结果；不完整的表达式只显示 `…`，按 `Enter` 后才报错。
- **跨会话记忆**：历史、记忆、角度、`ans`、绘图函数和缩放范围以原子方式写入 JSON 会话文件；文件损坏或缺失时静默回退，不影响启动。
- **剪贴板**：`Ctrl+V` 粘贴并清洗换行/控制字符，`F5` 复制当前结果；Windows 用 Win32 API，Linux / macOS / Android 依次尝试 `termux-clipboard-*` / `pbcopy` / `wl-copy` / `xclip` / `xsel`，装哪个用哪个，一个都没有就静默降级。
- **字符画缩放**：巴风特羊头、全视之眼、550W 标题和 NASA 字符画会按终端大小降采样；默认 110×34 窗口下，550W 标题按原始宽度显示。
- **550W 会话彩蛋**：MOSS 终端状态只保存在内存里，`save_session()` 完全忽略它；连接动画、终端布局和单条随机台词都有独立测试，避免误写入历史会话。
- **NASA 会话彩蛋**：访问门户、访问码、近地轨道状态、卫星、地面站、轨道视窗与遥测都不会写入会话文件；密码流程、授权过渡、可视化控制台和英文渲染都有独立测试。
- **股市会话彩蛋**：`stock` 终端整体是纯函数渲染，同样的状态与 tick 永远产出同一帧；行情全部为内存中的模拟数据，不联网、不落盘，退出即恢复计算器。
- **测试覆盖**：`test_calculator.py` 的 138 项测试覆盖解析、求值、格式化、单位换算、分数与科学计数法、交互、绘图、持久化、彩蛋、AI 通道配置、中英两种语言、多种终端尺寸的渲染、写出字节的换行/滚动行为（用内置 VT 模拟器回放）、.deb 包的组装，以及 macOS/Termux 的产物命名与剪贴板后端；CI 在 Ubuntu、Windows、macOS（arm64 + Intel）四个平台各跑一遍。

## 文件

```
cui-calculator/
├─ calculator.py       # 全部逻辑（含 UI，中英双语）
├─ test_calculator.py  # 标准库 unittest 测试
├─ main.py             # Android / 触屏版入口（Kivy）
├─ mobile_core.py      # 触屏版内核：会话、键盘、AI 设置（不依赖 Kivy）
├─ mobile_theme.py     # 触屏版配色与字体
├─ test_mobile.py      # 触屏版测试
├─ buildozer.spec      # python-for-android 打包配置
├─ build_exe.py        # 按当前系统构建中文/英文两个单文件程序
├─ build_deb.py        # 把 Linux 二进制打成 Debian 包 .deb
├─ install.sh          # Linux / macOS 用户级安装/卸载脚本
├─ install-termux.sh   # Android（Termux）安装/卸载脚本
├─ assets/             # 图标 + 子集化中文字体（OFL）
├─ tools/              # 字体子集化、图标生成、桌面 UI 预览
├─ run-calculator.bat  # Windows 启动器（调窗口、开 UTF-8）
├─ run-calculator-en.bat # Windows 启动器，英文界面
├─ .github/workflows/build.yml # CI：四平台测试 + APK + 打 tag 时自动发版
├─ LICENSE             # MIT
├─ README.md           # English（仓库首页）
└─ README.zh.md        # 简体中文
```

## 可执行文件（Windows / Linux / macOS / Android）

每个 [Release](https://github.com/cotro1/nebula-calc/releases) 都附带八个单文件程序，外加一个 Debian 安装包、一个正式签名的 Android APK，以及每种架构一张 macOS 磁盘映像：

| 文件 | 平台 | 默认界面 |
| --- | --- | --- |
| `NEBULA_CALC.exe` | Windows x64 | 中文 |
| `NEBULA_CALC_EN.exe` | Windows x64 | 英文 |
| `NEBULA_CALC-linux-x86_64` | Linux x86_64 | 中文 |
| `NEBULA_CALC_EN-linux-x86_64` | Linux x86_64 | 英文 |
| `NEBULA_CALC-macos-arm64` | macOS Apple Silicon | 中文 |
| `NEBULA_CALC_EN-macos-arm64` | macOS Apple Silicon | 英文 |
| `NEBULA_CALC-macos-x86_64` | macOS Intel | 中文 |
| `NEBULA_CALC_EN-macos-x86_64` | macOS Intel | 英文 |
| `nebula-calc_1.17_amd64.deb` | Debian / Ubuntu x86_64 | 中英双份 |
| `nebula-calc-1.17-arm64-v8a.apk` | Android 5.0+ arm64 | 中英双语（App 内切换） |
| `NEBULA_CALC-1.17-macos-arm64.dmg` | macOS Apple Silicon | 中英双份 + 启动器 |
| `NEBULA_CALC-1.17-macos-x86_64.dmg` | macOS Intel | 中英双份 + 启动器 |

同一个程序，只是默认语言不同；`--lang zh` / `--lang en` 对每个二进制都生效，换语言不用重新下载，也不需要装 Python。exe 未做代码签名，首次运行可能被 SmartScreen 拦一下：更多信息 → 仍要运行。Linux 和 macOS 的二进制下载后要先加执行权限：

```bash
chmod +x NEBULA_CALC-macos-arm64
./NEBULA_CALC-macos-arm64
```

macOS 还会被 Gatekeeper 拦一次（文件带 quarantine 属性、且没做公证）：

```bash
xattr -d com.apple.quarantine NEBULA_CALC-macos-arm64
```

想解封一次了事，就 `xattr -d com.apple.quarantine dist/*` 对自己拷过去的文件批量处理。Intel Mac 用 `-x86_64` 那两个，Apple Silicon 用 `-arm64` 那两个；跑错了会直接报 `bad CPU type`。

在 Mac 上更省事的是直接下 `.dmg`：挂载后双击 `Run Nebula Calc.command`，它会自动挑当前机器能跑的那个二进制、清掉隔离标记、帮你把 Terminal 开起来。第一次打开可能还会被拦一次（右键 → 打开），压缩包里那份 `How to open.txt` 中英双语写了所有绕法。

### Debian / Ubuntu：装 deb 包

```bash
sudo dpkg -i nebula-calc_1.17_amd64.deb
nebula-calc          # 中文界面
nebula-calc-en       # 英文界面
sudo dpkg -r nebula-calc   # 卸载
```

装完会得到 `/usr/bin/nebula-calc` 和 `/usr/bin/nebula-calc-en` 两个命令、一个桌面入口（应用菜单里搜 NEBULA CALC，双击开终端跑）和 256×256 图标。依赖只有 `libc6 (>= 2.17)`，不用装 Python。

包里的二进制是在 CI 的 ubuntu runner 上用 PyInstaller 冻结的，`.deb` 本身由 `build_deb.py` 用纯 Python 手工组装（ar + tar，不依赖 `dpkg-deb`），所以构建机不需要任何 Debian 打包工具；CI 里会 `dpkg-deb --info` / `--contents` 检查结构，再 `dpkg -i` 真装一遍、跑 `nebula-calc --version` 和 `--demo`、最后 `dpkg -r` 卸掉。

### macOS：为什么不做 `.app`

`.dmg` 里装的是两个冻结好的二进制 + 每个语言一个 `.command` 启动器，不是 `.app` 包：这程序本身就是终端界面，包成 App 只是多一层窗口壳、一份二进制副本，还多一个会被拦的签名。从源码装更短：

```bash
git clone https://github.com/cotro1/nebula-calc.git
cd nebula-calc
./install.sh          # 装到 ~/.local/share/nebula-calc，启动器进 ~/.local/bin
```

脚本检测到 Darwin 时会跳过 Linux 的 `.desktop` 入口，改为提示加个别名。注意 macOS 自带的 `python3` 只有 3.9（Command Line Tools 版本），程序要求 3.10+，所以更省事的做法是先 `brew install python@3.12`；`pbcopy` / `pbpaste` 系统自带，`^V` 粘贴和 `F5` 复制结果开箱可用，`⌘V` 走终端自己的粘贴也能把内容打进输入框。

### Android：安装 APK

Release 里的 `nebula-calc-<版本>-arm64-v8a.apk` 是原生安卓应用（Kivy + python-for-android），界面按触屏重做，算术内核仍是同一份 `calculator.py`——`mobile_core.py` 只做了一层包装，所以优先级、隐式乘号、单位换算、`ANS`、角度制跟桌面版逐位一致。

```bash
adb install -r nebula-calc-1.17-arm64-v8a.apk
```

不用 adb 的话：把 APK 传到手机，点开安装，系统会提示「允许安装未知应用」，同意即可。签名用的是项目自己的 release 密钥（存在 CI secrets 里，不是每次重新生成的 debug 密钥），所以新版本能直接覆盖旧版本安装，Komi Store 这类商店也能就地推送更新。需要 Android 5.0+ 的 arm64 设备。

界面是深色终端风：顶栏是 `NEBULA CALC` 与 AI 状态点，中间是滚动回放区，底部是两页键盘——`ƒx` 切到科学函数页（sin/cos/tan、ln/log/exp、`x²`、`n!`、`M+`/`MR`/`MC`）。

结果面板上方那行**就是输入框**，点一下直接调起手机自带的键盘（用你自己的输入法、布局和联想词），打出来的字符实时同步回会话，预览结果跟着变；系统键盘弹起时下方键盘自动让位，点别处收回。不想调键盘就直接按下方键帽，两条路写的是同一个缓冲区。

四套主题在设置页顶部选，点一下立刻换：

| 主题 | 风格 |
| --- | --- |
| `NEBULA` | 现代极简暗色，单一主色强调 |
| `HUD` | 科幻仪表盘，网格底纹 + 扫描线 + 发光描边 |
| `FROST` | 毛玻璃，背景光斑 + 半透明分层 + 大圆角 |
| `DAY` | 亮色极简，白底 + 柔和阴影 |

选择写进 `prefs.json`，下次启动还是那套。

彩蛋和 AI 都保留了，只是换了个身体：

- **`550w`**：在键盘上敲不出来，先点输入行用系统键盘打，或者直接点顶栏的 `550W` 按钮。会走一遍同样的握手脚本（ROUTE → QL-7 → ID → ACL → LINK），2 成概率被权限矩阵拒绝。成功后可以在底部输入框里直接跟 MOSS 说话。
- **`?问题`**：以问号开头的输入会走 AI 通道。例如 `?这个月还剩多少天`。
- **AI 设置**：点顶栏的 ●（未配置时是琥珀色，配好变绿），填 `base` / `model` / `api key`，可以「保存并测试」。key 只写进应用私有目录（`.../files/ai.json`），不进日志、不进版本库。

和终端版相比少了两样：函数图像（终端里是字符画）和 NASA / A股彩蛋。这两个是重度依赖字符网格的 ASCII 演出，手机上重做得不偿失，所以只保留了 550W。

### Android：Termux

如果设备装不了 APK（旧架构、或者你就是想在 shell 里跑），Termux 里跑的是同一份 `calculator.py`：

```bash
pkg update && pkg install python git termux-api   # termux-api 管剪贴板，可选
git clone https://github.com/cotro1/nebula-calc.git
cd nebula-calc
sh install-termux.sh
nebula-calc          # 中文界面
nebula-calc-en       # 英文界面
```

`install-termux.sh` 会把 `calculator.py` 放到 `~/.local/share/nebula-calc`，把两个启动器写进 `$PREFIX/bin`（Termux 本来就在 PATH 里），`sh install-termux.sh --uninstall` 干净卸掉。装在别的系统上它会被自己的守卫拦住，不会污染桌面环境。

手机上还有两件事要手动处理，脚本跑完会再提示一遍：

- **F1–F12 没有实体键**。在 `~/.termux/termux.properties` 里给扩展键栏加上 `F1`…`F6`，再 `termux-reload-settings`，就能用 F2 切角度、F5 复制、F6 开图像。
- **Termux 默认字体没有中文**，中文界面会显示成方块：装一个中文等宽字体（Termux:Styling），或者先用 `nebula-calc-en`。

剪贴板走 `termux-clipboard-get` / `termux-clipboard-set`（Termux:API 提供），没装的话 `^V` 和 F5 自动降级为不可用，不会报错。

从源码重新构建（PyInstaller 不能交叉编译，在哪个系统跑就产出哪个系统的二进制）：

```bash
python -m pip install pyinstaller
python build_exe.py      # dist/NEBULA_CALC*：Windows .exe / -linux-<arch> / -macos-arm64| -macos-x86_64
python build_deb.py      # 只在 Linux 上可用，产出 dist/nebula-calc_<版本>_<架构>.deb
```

产物是 `dist/NEBULA_CALC.exe` / `dist/NEBULA_CALC_EN.exe`（Windows）、`dist/NEBULA_CALC-linux-x86_64`（Linux）或 `dist/NEBULA_CALC-macos-arm64`（macOS）。英文版只是一个入口 stub，在调用 `main()` 前设置 `NEBULA_LANG=en`，所以 `calculator.py` 仍然是唯一的代码来源。

## 多语言

界面支持中英双语，共用同一份代码：

```bash
python calculator.py --lang en        # 英文界面
NEBULA_LANG=en python calculator.py   # 用环境变量指定
python calculator.py --lang zh        # 切回中文（默认）
```

所有文案在调用处仍以中文书写，经 `t()` 查 `EN_TEXT` 表输出，因此两种语言共用同一套布局与宽度计算，不会各自跑偏；加第三种语言只需再补一张表。

## 许可证

[MIT License](LICENSE) © 2026 cotro1

## 彩蛋：550W / MOSS 终端

在输入框敲 `550w` 回车，触发四幕式进入流程：访问警告（红字闪烁）→ 启动序列（打字机）→ 握手进度（带卡顿抖动）→ 授权（绿色闪烁）。成功后进入 MOSS 终端。

终端内可用命令：

| 命令 | 作用 |
| --- | --- |
| 任意文字 | 和 MOSS 对话（需先配置 API key） |
| `ai` | 查看 AI 通道状态（端点、模型、key 掩码、配置文件路径） |
| `ai key <key>` | 保存 API key；只输入 `ai key` 会进入掩码输入，可 `^V` 粘贴 |
| `ai base <url>` | 设置 OpenAI 兼容端点（默认 `https://api.deepseek.com/v1`） |
| `ai model <name>` | 设置模型名（默认 `deepseek-chat`） |
| `ai test` | 发一句探针，验证通道是否通 |
| `ai reset` | 清除已保存的 AI 配置 |
| `sudo` | 请求超级管理员权限（密码：`550w`） |
| `help` / `?` | 显示命令帮助 |
| `clear` / `cls` | 清屏 |
| `exit` / `quit` | 退出，返回计算器 |
| 其他任意内容 | 提权后交给本机 PowerShell 执行，输出逐行回显 |

### 普通模式下的 AI 通道

未提权时终端不能执行命令，但可以作为 MOSS 的对话通道：

```
MOSS://550W > ai key sk-xxxxxxxxxxxxxxxx
[SYS] API key 已保存 · sk-xx****xxxx
[SYS] 通道就绪 · 直接输入问题与 MOSS 对话
MOSS://550W > 帮我算下 10 万块年化 15% 存三年
[SYS] MOSS 正在推演...
MOSS > 复利口径下 100000×(1+0.15)³ ≈ 152087.5，三年收益约 52087.5 元。
```

- 请求在后台线程里走，界面不会冻住；回答按行逐行出现，`^C` 随时退出。
- 配置就在终端里：输入 `ai key sk-xxx` 回车；或者只输入 `ai key` 回车，然后用 `^V` 粘贴。`ai` 可以随时查看当前状态。
- 任何 OpenAI 兼容服务都能用：DeepSeek、Kimi、智谱、通义、OpenAI、本地 Ollama / vLLM，改 `ai base` 和 `ai model` 即可。
- **配置优先级**：环境变量 `NEBULA_AI_KEY` / `NEBULA_AI_BASE` / `NEBULA_AI_MODEL` > 配置文件 > 内置默认值。
- key 保存在 `~/.nebula-calc/ai.json`（POSIX 下权限 `600`），**不写入会话文件、不进 git**；需要换路径时设 `NEBULA_AI_CONFIG`。
- 终端里只会显示掩码（如 `sk-ab****cdef`），不会把完整 key 回显出来，也不会把 key 拼进对话历史。
- 上下文保留最近 4 轮，避免越聊越贵；`ai reset` 会清掉 key 与对话历史。
- 没配 key 时输入普通文字，只会提示 `[SYS] 未配置 AI 通道 · 输入 ai key 回车，然后 ^V 粘贴 key`，不会再出现「权限不足」的拒绝行。

- 密码输错会显示「已拒绝访问 / IP 已记录 / 已加入异常人员黑名单」，停留约 3 秒后自动踢回计算器，且本次进程内无法再次连接 550W（黑名单仅在内存，重启即解除）。
- ⚠️ **安全提示**：提权后终端会真实调用本机 PowerShell 执行你输入的命令，等价于一个本地 shell。请只在自己的机器上使用，不要把这个程序交给不受信任的人运行。

## 彩蛋：NASA 轨道访问门户

在输入框敲 `nasa` 回车，会先打开一片闪烁星空的 NASA 访问门户：NASA 字符画、任务操作员卡片和掩码访问码输入框。访问码为 `nasa`；输错会显示 `ACCESS DENIED · CODE NOT RECOGNIZED` 并留在门户，按 `Esc` 返回计算器。

认证成功后：

- 播放一段短促的 `ACCESS GRANTED` 授权过渡；
- 原来的表达式框与历史框替换为接近可视化的 `LEO MISSION CONTROL`；
- 左侧是动态轨道视窗：地球、多条嵌套轨道、沿各自轨道缓慢漂移的卫星和星空；
- 右侧是实时仪表：高度、速度、信号、过境进度、倾角、太阳能电流，以及 S 波段信号瀑布；
- 底部显示地面站、AOS/LOS、任务状态和 `^C` 退出提示；
- 按 `^C` 退出程序并重启后，普通计算器、历史框和原标题全部恢复；NASA 状态不会写入会话文件。

## 更新日志

### 1.17

- **macOS 磁盘映像**：Release 里除了裸二进制，现在还有 `NEBULA_CALC-<版本>-macos-<架构>.dmg`——中英两版二进制、各一个 `.command` 启动器、一份中英双语的 `How to open.txt`，加应用图标。双击启动器即可：它自动挑当前机器能跑的二进制、清掉隔离标记、把 Terminal 开起来。不做 `.app` 包，因为这程序本身就是终端界面，包一层只是多了窗口壳和一个会被拦的签名。CI 会真的挂载每张镜像、重新列一遍内容物，残缺的 dmg 发不出去。
- **APK 换成正式签名**：Android 构建从 `buildozer android debug` 改成 `android release`，用项目自己的 keystore（存在 CI secrets 里）签名。签名标识跨版本固定，意味着新版本能直接覆盖旧版本安装；会校验签名的商店（Komi Store 这类）也能就地推送更新，而不是让用户卸载重装。资产统一改名成 `nebula-calc-<版本>-arm64-v8a.apk`，上传前 CI 用 `apksigner --print-certs` 验一遍。
- 桌面二进制、`.deb` 和程序本身除版本号外没有改动。

### 1.16

- **输入行接上系统键盘**：结果面板上方那行以前只是显示文字，点它没有任何反应；现在它是一个真正的输入框，点一下直接调起手机自带键盘，用你自己的输入法、布局和联想词，敲出来的字符实时同步进会话缓冲，预览结果同步刷新。自绘键盘仍然可用，两条路写的是同一个 buffer。系统键盘弹起时下方键盘自动收起、日志区独占整屏，失焦后再收回。
- **四套主题**：`NEBULA`（现代极简暗）、`HUD`（网格 + 扫描线 + 发光描边）、`FROST`（背景光斑 + 半透明分层）、`DAY`（亮色极简）。设置页顶部的色卡点一下立即重建界面，选择写进 `prefs.json`。
- **真的粗体**：字体子集从一套变两套（Regular / Bold），标题与结果走 700，正文 400，层级不再靠字号硬撑。`tools/make_font.py` 支持 `--style regular|bold`。
- **键帽分三档**：数字、运算、函数三种底色与文字色拉开差距；等号键字号单独放大到 26sp；结果独立成卡片面板，不再浮在背景上。
- **补 22 条移动端英文翻译**，并加了一条扫描测试：`main.py` 里凡是 `t("中文")` 的字面量都必须能在 `EN_TEXT` 里查到，防止英文界面漏出中文。
- 测试从 184 项增加到 189 项。

### 1.15

- **新增 Android APK**：`main.py` + `mobile_core.py` + `mobile_theme.py` 是一个 Kivy 应用，`buildozer.spec` 交给 python-for-android 打成 `arm64-v8a` 的 APK。CI 里加了 `android` job，产物随 Release 一起发布，和桌面二进制并列。
- **算术内核完全复用**：`mobile_core.py` 直接 `import calculator`，调用同一套 `calc()` / `normalize()` / `fmt_number()`，没有第二份解析器。测试用 `test_calculator` 与 `test_mobile` 双向跑通，防止两端漂移。
- **界面为触屏重做**：深色终端风，滚动回放区 + 两页键盘（基础 / 科学），输入行可点开系统键盘打长表达式。`ANS`、`±`、角度制、`M+`/`MR`/`MC` 都在键盘上。
- **550W 彩蛋按触屏重写**：同样的握手脚本与拒绝概率，打字机逐行揭示；连上之后可以在输入框里直接跟 MOSS 对话，用的是同一套 AI 通道。
- **AI 通道有了移动端配置页**：填 `base` / `model` / `api key`，「保存并测试」会真发一次请求验证连通性。key 存应用私有目录，不进日志。
- **字体子集化**：系统 Noto Sans SC（OFL）裁到 GB2312 全字集 + 数学符号 + 图标区，8.1 MB → 1.98 MB。`tools/make_font.py` 可复现；生成时若漏掉 `U+0020`，空格会全部渲染成方块——这条坑写进了脚本注释。
- CI 测试项从 138 增加到 184。

### 1.14

- **新增 macOS 支持**：`build_exe.py` 在 Darwin 上产出 `NEBULA_CALC-macos-arm64` / `-macos-x86_64`（连同英文版）；`install.sh` 在 macOS 上跳过 `.desktop` 入口，改为提示加 shell 别名。剪贴板走系统自带的 `pbcopy` / `pbpaste`。
- **新增 Android（Termux）支持**：`install-termux.sh` 把源码装到 `$HOME/.local/share/nebula-calc`、启动器写进 `$PREFIX/bin`，带非 Termux 环境守卫；剪贴板接 `termux-clipboard-get` / `termux-clipboard-set`，没装 Termux:API 时自动降级。
- CI 从双平台扩到四平台：`ubuntu-latest`、`windows-latest`、`macos-15`（Apple Silicon）、`macos-15-intel`（GitHub 已停用 macos-13，改用 Intel 替代镜像）。发布资产变成六个二进制 + 一个 deb。
- macOS 端保留全部功能：真彩色、`?1049h` 备用屏、raw 键盘、函数图像、彩蛋、AI 通道都一样，只是把「本机 shell」从 PowerShell 换成 `/bin/sh`。

### 1.13

- **修大屏设备上的闪屏和错位**：以前每帧都是「光标归位 + 整屏文本重写」，一秒钟重画三到六次；换行依赖终端把 LF 当 CRLF（Windows 控制台的历史行为），在鸿合这类大屏的终端/安卓终端里 LF 只下移不回行首，画面就会一路错位并不断上滚。
- 现在每行都用**绝对光标定位**（`CSI row;1H`）单独写，行内先截到 `cols - 1` 再用 `EL` 擦掉最后一格——终端永远不会自动换行，也就永远不会把画面顶上去一行。
- **只重画变化的行**：帧内容一样的行直接跳过，空闲时一帧都不写；MOSS 打点、NASA 轨道这类动画只重画真正变了的那几行，颜色相邻的旧帧也不会整屏闪一下。
- 终端窗口小于 40×16 时按**真实尺寸**裁剪，不再用 40×16 的假画布去写一个更小的屏幕（那会多出几行，正好把画面挤上去）。
- 去掉了关闭自动换行的 `DECAWM` 开关，这个序列在部分嵌入式终端上会被误解析。
- 新增 8 项测试（共 132 项），其中用一个极小的 VT100 模拟器回放真正写出的字节，断言零换行、零滚动、画面逐行还原，且未变化的行确实没写。

### 1.12

- 550W 普通模式（未提权）新增 AI 对话通道：配置 API key 后，直接打字就是在和 MOSS 说话，回答按行逐行浮现，请求在后台线程里跑，界面不冻结；没配 key 时只提示如何配置，不再弹「权限不足」。
- 新增 `ai` 命令族：`ai` 查状态、`ai key` 存 key（掩码输入，支持 `^V` 粘贴）、`ai base` / `ai model` 换端点与模型、`ai test` 探针、`ai reset` 清空。
- 没配 key 时输入普通文字不再弹 `[DENY] 权限不足`，只提示怎么配置；`ai` 状态里也会显示 `API KEY · 未设置` 和配置方法。
- 新增 `build_deb.py`：把 Linux 二进制打成 Debian 包（`nebula-calc_1.12_amd64.deb`），一次装好中英两个命令、桌面入口和图标，依赖只有 `libc6`；CI 会真装一遍、跑 `--version` / `--demo` 再卸掉。
- `ai` 状态在未配置时明确写出「API KEY · 未设置」和配置方式；端点行显示的是你填的 base，不再显示拼好的 `/chat/completions`。
- 任何 OpenAI 兼容服务都能接（DeepSeek / Kimi / 智谱 / OpenAI / 本地 Ollama），默认 `https://api.deepseek.com/v1` + `deepseek-chat`；环境变量 `NEBULA_AI_KEY`、`NEBULA_AI_BASE`、`NEBULA_AI_MODEL` 优先于配置文件。
- key 存在 `~/.nebula-calc/ai.json`（POSIX 权限 `600`），只在终端显示掩码，不写入会话文件、不进对话历史。
- 中文/英文双版本同步；新增 27 项测试（共 124 项），覆盖配置优先级、掩码、请求格式、HTTP/传输错误、逐行揭示、busy 动画、帧宽自适应、未配置状态的提示，以及 .deb 的成员顺序、control 字段、md5sums 与安装路径。

### 1.11

- 新增 `stock` 彩蛋（也认 `a股`、`股市`）：一块 A 股行情终端，红涨绿跌，含指数条、自选股、分时火花线、滚动快讯、韭菜指数、板块热度与涨跌家数。
- `Enter` 进入个股详情：面积图分时走势、五档买卖盘（带挂单量条）、今日最高/最低、振幅、成交量、换手率与市盈率。
- 交互：`↑↓` 选股、`←→` 翻页、`Enter` 详情、`Esc` 逐级返回；状态只保存在内存里，退出后恢复普通计算器。
- 版面按终端尺寸自适应：窄屏指数折成两行两列并少显示几只股票，宽屏自动加长分时线；数字列统一右对齐，表头加亮色与分隔线，数据行加斑马纹，并整体提高了配色对比度。
- 新增 6 项测试（共 97 项），覆盖触发词、多尺寸渲染、红涨绿跌色值、详情页与英文界面无中文泄漏。

### 1.10

- **Linux 支持**：Windows 与 Linux 功能完全一致，同一份 `calculator.py` 不增分支地跑在两个平台上。
- 输入层在 Linux/macOS 走 POSIX 路径：`termios` 原始模式 + `select` 轮询，方向键、`Home`/`End`/`PgUp`/`PgDn`、`Delete`、`F1`–`F8` 和 `^A`–`^W` 全部可用，UTF-8 多字节字符（中文、框线、盲文点阵）按字节边界拼装，不会截断。
- 鼠标点击（NASA 控制台里点卫星）在 Linux 上用标准 SGR 序列（`ESC [ < b ; x ; y M`），退出时关闭上报、恢复终端。
- 剪贴板在 Linux 上自动挑 `wl-copy` → `xclip` → `xsel` → `pbcopy`；缺失时静默降级，`^V` / F5 不做任何事，程序其余部分不受影响。
- 会话文件路径：Windows 用 `%APPDATA%\NebulaCalc`，Linux 用 `$XDG_STATE_HOME/nebula-calc`（回退 `~/.local/state`）。
- 新增 `install.sh`：装到 `~/.local/share/nebula-calc`，在 `~/.local/bin` 生成 `nebula-calc`（中文）和 `nebula-calc-en`（英文）两个启动器，附桌面项，`--uninstall` 一键清理，全程不需要 sudo。
- `build_exe.py` 改为按宿主平台构建：Windows 产出 `.exe`，Linux 产出 `NEBULA_CALC-linux-x86_64` 并自动加执行权限；PyInstaller 不做交叉编译。
- 新增 GitHub Actions：`ubuntu` 与 `windows` 双平台跑同一套 91 项测试，打 `v*` tag 时两边各自构建并汇总成一个 Release。
- 550W 彩蛋里的 `sudo` 提权在 Linux 上执行 `sh -c`，提示符从 `PS >` 变成 `$ `。

### 1.9

- 新增 `nasa` 彩蛋：先进入近地轨道访问门户，认证后走进伪造的任务控制台。
- 门户由星空、NASA 字符画、任务操作员卡片和掩码访问码输入框组成；访问码为 `nasa`，输错在原地拒绝，`Esc` 返回，`^C` 退出。
- 认证通过后播放短促的 `ACCESS GRANTED` 过渡，进入 `LEO MISSION CONTROL`：动态轨道视窗（地球、三条嵌套轨道、七颗卫星沿各自轨道缓慢漂移、星空）、实时高度/速度/信号/过境/倾角/太阳能仪表、S 波段信号瀑布、地面站 AOS/LOS 数据和命令终端。
- 卫星可点击查看单星详情，标记不会互相重叠。
- 门户与控制台状态只保存在内存里，不写入会话文件；重启后恢复普通计算器。
- 新增应用图标（四角星芒），中英两个 Windows 构建都已接入。
- 新增 13 项测试（共 91 项）。

### 1.7

- **单位换算**：`:unit 10 km mi`，覆盖长度、质量、时间、面积、体积、速度、数据量、角度、压力、能量、功率、温度十二类。`10km mi`、`10 km to mi`、中文单位名（公里、摄氏度）都能用；温度单独处理 C/F/K 的偏移。
- **小数化分数**：`:frac 0.75` → `3/4`，能读时给带分数，无理数诚实标 `≈`。
- **科学计数法**：`:sci 1.23e10` → `1.23 × 10^10`；大整数逐位保留，不走浮点。
- 换算结果写入 `ans` 与历史，可以直接接着算。
- 新增 10 项测试（共 78 项）。

### 1.6

- 新增 `god` 彩蛋：旋转的 3D 金色十字架。真渲染而非贴图——表面点云、z-buffer、逐面光照、倒角与光晕，中英双语标题，任意键跳过。
- 新增 6 项测试：触发路由、剪影形状、极小终端、旋转明暗、英文标题、背景复原（共 68 项）。

### 1.5

- **中英双语界面**：`--lang en` 或环境变量 `NEBULA_LANG=en` 可将整个界面、两个彩蛋、《地狱之诗》与 MOSS 台词全部切换为英文；中文仍是默认语言且文案未作改动。
- 翻译采用查表方式（`EN_TEXT`），调用处仍写中文，两种语言共用同一套布局与宽度计算。
- 新增 `README.en.md` 与 `run-calculator-en.bat`。
- `--help` 的输出跟随所选语言，并补充 `--lang` 说明。

### 1.4

- `550w` 进入流程升级为四幕：访问警告 → 启动序列 → 握手进度 → 授权，进度条带偶发卡顿，更接近真实握手。
- MOSS 终端新增 `sudo` 超管：密码 `550w` 提权；密码错误则红字显示「已拒绝访问 / IP 已记录 / 已加入异常人员黑名单」，自动踢回计算器并锁定本次会话。
- MOSS 终端接入本机 PowerShell：提权后可执行任意命令并逐行回显，内置 `help` / `clear` / `exit`。
- 修复 MOSS 终端内输入命令时不显示已输入字符的问题。
- 新增 `MIT LICENSE`；测试增至 55 项。

### 1.3

- 新增 `550w` / MOSS 彩蛋：伪造服务器连接进度、550W 字符画标题和终端面板。
- MOSS 模式会隐藏历史框和表达式输入框，只随机输出一句台词，并去掉 `BaiduBaidu` / `BaiduBaidu+1` 水印。
- 彩蛋状态仅在当前进程中有效，不写入会话文件；重启后恢复普通计算器。
- 测试增至 51 项。

### 1.2

- 新增函数图像模式：`F6` 一键切换，输入含 `x` 的表达式即可实时绘制。
- 使用盲文点阵渲染曲线，自动选择 x 范围与 y 缩放，能避开 `1/x`、`tan(x)` 的极点。
- 新增 `PgUp/PgDn` 缩放，以及 `:plot`、`:range`、`:resetgraph`、`:calc` 命令。
- 绘图函数、自动/固定范围和模式会随会话持久化；`F5` 在绘图模式下复制当前 `f(x)`。
- 绘图错误（未知函数、语法错误、无定义点）会直接显示在图像面板，不影响界面。
- 测试增至 43 项。

### 1.1

- 修复 `log2()`、`log10()`、`atan2()` 等函数名以数字结尾时被隐式乘法误拆的问题。
- 修复 `√(16)+∛(27)+…` 里根号自带括号与用户括号叠加、导致后续表达式被吞进根号的问题。
- 所有算术/函数类型错误现在统一转为友好错误，不再可能从界面里抛出 traceback。
- 新增 `root ncr npr comb perm mod clamp lerp sec csc cot asinh acosh atanh log1p expm1 gamma erf erfc degrees radians` 与常量 `phi`。
- 新增历史/记忆/角度/`ans` 跨会话持久化，以及 `--no-save`。
- 新增 `Ctrl+V` 粘贴、`F5` 复制结果。
- 矮窗口下减少历史行并合并提示，40 列宽也能完整显示边框。
- 终端缩放时自动重排，不再需要按键触发重绘。
- 新增 `test_calculator.py`，共 36 项测试。
