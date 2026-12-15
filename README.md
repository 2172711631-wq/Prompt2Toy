<div align="center">

# Prompt2Toy

**一句话设计一个角色，做成桌上的小手办和键盘上的 Esc。**

**中文** · [English](README.en.md) · [下载技能包](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/full-color-figurine.zip) · [全部下载](https://github.com/2172711631-wq/Prompt2Toy/releases/tag/v0.1.0) · [MIT](LICENSE)

</div>

| 今天也不想上班 · 趴睡橘猫 | 冬日热可可 · 捧杯企鹅 |
| :---: | :---: |
| <img src="docs/images/nap-keycap.png" alt="深蓝金边键帽上的趴睡橘猫" width="360"> | <img src="docs/images/cocoa-keycap.png" alt="青色键帽上戴红帽捧热可可的企鹅" width="360"> |
| [下载 1U 键帽](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/nap-keycap.zip) · 18.11 mm 高 | [下载 1U 键帽](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/cocoa-keycap.zip) · 23.36 mm 高 |
| <img src="docs/images/nap-figure.png" alt="橘猫圆底手办" width="310"> | <img src="docs/images/cocoa-figure.png" alt="企鹅圆底手办" width="310"> |
| [下载 45 mm 小手办](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/nap-figure.zip) | [下载 45 mm 小手办](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/cocoa-figure.zip) |

*以上是从全彩 OBJ 压缩包重新导入 Blender 后渲染的模型。尚未实际打印或试装。*

## 从一个动作开始

> 一只戴红帽的小企鹅，双翅抱着热可可，杯口浮两颗棉花糖。做一个 45 毫米手办，再做一个同款键帽。

Prompt2Toy 是一套免费的本地建模脚本和 AI 技能。AI 把动作、轮廓和颜色写进可修改的 JSON 配方，Python 负责合并实体、制作底座、生成贴图和导出。换成键帽时只缩放角色，保留十字孔的尺寸。

**不用 AI 也可以直接运行示例。** 脚本无需项目账号、API 密钥或云端建模积分。你选择的 AI 工具可能另行收费。想试试改色？把 [橘猫配方](examples/nap.json) 里的 `sea` 换成 `#12685B`，重新生成就能得到松绿色底座。

## 让 AI 做一款新的

1. 下载 [技能 ZIP](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/full-color-figurine.zip)，解压得到 `full-color-figurine` 文件夹。保留内部目录结构。
2. 用能读写本地文件和运行命令的 AI 打开这个目录。也可以把整个文件夹安装到支持 `SKILL.md` 的工具里。Codex 用户可放到 `~/.codex/skills/`，已有同名版本请先备份。
3. 新开会话，复制下面的提示词。把海豹、围巾和橙子换成自己的创意即可。

~~~text
请读 SKILL.md，按 full-color-figurine 流程做一只抱着橙子的小海豹。
围巾用蓝色，尾鳍从背后露出来。做一份圆底总高 45 mm 的手办和同款普通 MX 1U 键帽。
请写新配方，在本地建模，检查道具连接和键帽底部，交付全彩 OBJ 包。
如果有 Blender，请重开工程检查颜色，并给我正面、背面和仰视图。
~~~

## 自己动手跑示例

在解压目录里打开终端。推荐 Python 3.12，以下用 `python` 表示该解释器，部分系统需使用 `python3`。

~~~sh
python -m venv .venv
~~~

激活环境。Windows PowerShell 运行 `.\.venv\Scripts\Activate.ps1`，macOS / Linux 运行 `source .venv/bin/activate`。

~~~sh
python -m pip install -r requirements.txt
python -B scripts/selftest.py
python scripts/build.py examples/nap.json keycap OUT/nap --texture 1024
python scripts/build.py examples/cocoa.json figure OUT/cocoa --height 45
~~~

每次指定一个新输出目录，避免覆盖上一次的设计。默认主色贴图为 8192 × 8192，试形时用 `--texture 1024` 可以节省内存。

**需要 Blender 工程和预览**时，安装 Blender 并添加 `--blender` 参数。如果 Blender 不在 PATH 中，把最后的 `blender` 改成带引号的程序完整路径。

~~~sh
python scripts/build.py examples/cocoa.json keycap OUT/cocoa-key --blender blender
~~~

| 输出 | 用途 |
|---|---|
| `print.zip` | 全彩模型，内含 OBJ、MTL、PNG。导入时按毫米解释尺寸，三个文件放在一起。 |
| `recipe.json`、`color.png` | 修改造型和配色。贴图按色块投影，同色区域可能共用 UV。 |
| `build.json` | 尺寸、体积、面片与键帽截面等数据。 |
| `proof/model.blend` | 选配 Blender 后生成，内含贴图和合并后的可编辑网格。 |
| `proof/*.png`、`proof/inspection.json` | 七个角度的模型图及重新导入后的检查结果。 |

## 键帽先试装

<img align="right" src="docs/images/socket.png" width="215" alt="MX 键帽仰视图，中央十字盲孔及外壳空腔">

当前配方针对普通高度 MX 十字轴 1U 装饰键帽。脚本在五个高度检查十字孔截面，用 19.05 mm 键距和 18.16 mm 邻键宽度估算间隙。建议先打一个[空白试装件](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/mx-blank.zip)，检查插入力、全键程和回弹。

~~~sh
python scripts/build.py examples/mx-blank.json keycap OUT/fit --clearance 0.03
~~~

这个示例把孔的每一侧放宽 0.03 mm。请根据工艺和实测调整，避免强行压入。详见 [MX 接口尺寸](references/mx.md)。

<br clear="right">

## 给设计师

- [配方与图元](references/recipe.md) · 用椭球、圆角盒、圆柱、凸包和管线组合造型。
- [概念与多视图](references/concept.md) · 设计可识别的轮廓和有支撑的动作。
- [模型精修](references/finishing.md) · 人物、布褶、毛发和复杂 UV 需要额外建模与人工复核。
- [检查范围](references/qa.md) · 用 Blender 检查可信的本地 GLB 或本工具生成的打印包。GLB 路线用于诊断，静态重心和厚度抽测不能替代试打。

已在 Windows、Python 3.12、Manifold3D 4.0、NumPy 2.5.3、Pillow 13 和 Blender 5.2 Alpha 上测试。欢迎通过 [Issues](https://github.com/2172711631-wq/Prompt2Toy/issues) 附上可分享的最小配方、软件版本和错误信息。提交前请移除本地路径和私人素材。

[MIT 许可](LICENSE) · 项目附带原创示例。外部模型、图片及第三方依赖按各自许可使用。
