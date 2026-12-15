---
name: full-color-figurine
description: 从一句创意、角色参考图或 GLB 制作全彩小手办和普通 MX 十字轴 1U 装饰键帽。适用于原创造型、提示词和三视图、Blender 修模、8K 底色贴图、打印检查、全彩 OBJ 套件和模型发布资料。Use for printable full-color figurines and artisan MX keycaps from prompts or existing 3D assets.
---

# 全彩手办制作与发布

先辨认用户要的是灵感、概念图、可编辑模型、局部修复还是可打印文件。用户要成品时在本机实际构建、回读和观察渲染，按需要修改到满足要求，交付能打开的文件。只要想法或图片时停在相应阶段。已有满意版本时只调整指定部位，同时保留原版。

## 一句话到模型

1. 从描述抓住一个可见动作、一处有辨识度的轮廓和一件与动作有关的道具。把姿势、前后连接、配色、底座写成简短设计说明。需要生图或多视图时读 [创意和视图](references/concept.md)。不要为了走流程强制用户先生成参考图。
2. 选择符合题材的路线。圆润小动物、食物、拟物、简单吉祥物适合 [参数建模](references/recipe.md)。由你把自然语言转成新的 JSON，在项目目录保存并运行脚本。优先修改造型和动作，不能仅给样例换色冒充用户的题材。复杂人物或已有模型走 [精修流程](references/finishing.md)，保留立体结构、UV 和识别细节。能力不足时说明能完成到哪个阶段。
3. 沿用已有规格。没有尺寸信息时，初稿可先按含圆底总高 45 mm 的小手办，或普通高度 MX 1U 装饰键帽制作，并标明假设。有具体键盘、指定工艺、底座或装配要求时依其约束。两款共用角色，单独设计安装处。任何键帽先读 [接口及实测](references/mx.md)。
4. 模型存在时检查实物尺寸和方向。对 GLB 可用下方命令生成检查工程与多视图。不要把带骨骼、分件、薄片或开放曲面的外部模型直接当成合格实体。若工具环境只有文本，提供可供执行的设计配方或建模步骤，并列出未执行部分。

## 本机执行

以下命令从技能根目录运行，输出路径改为本次项目中的新目录。用独立 Python 环境安装 requirements.txt。Blender 路径可传绝对路径。优先查找 ~/.codex/venvs/full-color-figurine 中的独立解释器，Windows 位于 Scripts/python.exe，其他系统通常为 bin/python。已有环境可用时跳过安装。首次使用可运行 python -B scripts/selftest.py 验证。桌面路径、软件安装位置、服务账号都不写死。若没有 Blender，省略 --blender 可以先生成打印包，标记待回读。

~~~sh
python -m pip install -r requirements.txt
python scripts/build.py examples/cocoa.json figure OUT/penguin --height 45 --blender blender
python scripts/build.py examples/nap.json keycap OUT/cat --blender blender
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/proof.py -- INPUT.glb OUT/inspection
~~~

## 交付前

- 打开模型的 hero、正背、左右、俯仰预览，不用概念图代替。重点看接触和遮挡、背面是否空泛、颜色串区、底部与预期结构。发现问题回到配方或源模型，另建修订目录，按同机位比对。需要局部加厚时保留设计间隙。
- 查 build.json 和 proof/inspection.json。脚本报错就停下定位，失败目录中的 ZIP 不作为验证通过的交付物。按 [打印检查](references/qa.md) 解释范围和缺失项。新模型默认独立 8K 主色图、打包图片的 Blender 工程、OBJ 全彩 ZIP 和预览。有明确交付范围时按用户指定。只做局部修改也要让最终输出彼此同步。
- 说明使用的尺寸、观察到的缺陷、检查范围和未实测项。分清本地检测、平台审核、实际打印。需要上架资料才读 [封面与表单](references/listing.md)。外发文件、确认授权或发布需符合用户明确意图。保留来源和 AI 辅助信息，渲染图明确标为渲染。
