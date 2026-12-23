# 素材与署名

本项目是独立影迷作品。片名、片尾致意和文字中提及的作品名称用于说明创作背景，不代表片方参与、认可或授权。工程没有收录电影、预告、剧照、原声文件、片方徽记或参考图集。独立创作的部分才适用项目许可。

## 项目内容

- Python、GLSL 和配套脚本按 [GPL-3.0-or-later](LICENSES/GPL-3.0.txt) 提供。
- 原创三维几何、镜头、运动数据、设计图、字标与文档按 [CC BY 4.0](LICENSES/CC-BY-4.0.txt) 提供。建议署名为「失序短片项目贡献者，《失序：太空电梯》」。保留出处和许可，注明自己的改动。
- Blender、FFmpeg 和 Python 包由使用者另行安装。仓库不捆绑这些程序及其二进制依赖。

片尾 MOSS 字形取意于[美术组公开的 550W 机房图版](https://www.gcores.com/articles/162106)。项目重新画了字形、调整了连接方式和粗细。项目许可仅适用于贡献者有权授权的原创部分，不涵盖第三方名称、商标或影片设定的权利。二次发布时请保留相应的素材署名，并按实际制作情况填写片尾。

## 地表

三张 8192 × 4096 地球贴图来自 [Solar System Scope](https://www.solarsystemscope.com/textures/)，许可为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。下载文件在 `assets` 中原样保存。成片的着色器按镜头调整了灯光密度、色彩、云层透射、海陆反射与球面投影。

| 资源 | 原始位置 |
| --- | --- |
| Earth Night Map | [8k_earth_nightmap.jpg](https://www.solarsystemscope.com/textures/download/8k_earth_nightmap.jpg) |
| Earth Clouds | [8k_earth_clouds.jpg](https://www.solarsystemscope.com/textures/download/8k_earth_clouds.jpg) |
| Earth Specular Map | [8k_earth_specular_map.tif](https://www.solarsystemscope.com/textures/download/8k_earth_specular_map.tif) |

`premiere16.py` 会将提供者、许可、链接与改动说明写入输出文件的备注。转码时这些信息可能丢失。再次发布成片时，请在作品或简介中保留相应的署名。以下文字可直接用于本项目原样输出的影片。

> 地球夜灯、云层与海陆反射贴图来自 Solar System Scope（https://www.solarsystemscope.com/textures/），采用 CC BY 4.0（https://creativecommons.org/licenses/by/4.0/）。本片调整了灯光密度、色彩、透射、反射与球面投影。

## 字体

字体各自遵循 [SIL Open Font License 1.1](https://openfontlicense.org/open-font-license-official-text/)。附带许可文本及原始版权声明。不能把字体单独售卖。衍生版本继续受 OFL 约束。

| 资源 | 变更及来源 | 随附文件 |
| --- | --- | --- |
| Lift Print Text、Heavy | 根据 [Adobe Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc) 500 与 900 两个字重静态化，修改字体家族名和内部命名 | [原版权及 OFL](type/NotoSansSC-OFL.txt) |
| Barlow Condensed | [The Barlow Project Authors](https://github.com/google/fonts/tree/main/ofl/barlowcondensed)，拉丁字母与数字 | [原版权及 OFL](type/Barlow-OFL.txt) |
| IBM Plex Mono SemiBold | [IBM](https://github.com/google/fonts/tree/main/ofl/ibmplexmono)，公开版下视监控数字 | [原版权及 OFL](type/Plex-OFL.txt) |

封面标题使用 [Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc) Black 字重，公开包收录渲染后的文字遮罩。

片尾两组署名使用 Adobe [思源宋体](https://github.com/adobe-fonts/source-han-serif) CN SemiBold。`design/byline` 只有这两个署名的排版轮廓和灰度遮罩，不含字体文件。需要改字时请另行取得原字库，参阅原字库所附的 SIL Open Font License。

## 声音

[24 条录音清单](sound/recordings.json) 仅列出原作者、来源页面、许可链接和制作所用文件校验值。各条目的来源页标示为 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。清单不取代录音者的说明。尤其是 [klangfabrik 的航天飞机录音](https://freesound.org/people/klangfabrik/sounds/220127/)，上传者说明其中含有再编辑的 NASA 等来源录音，使用前请核查来源链。仓库未收录这些录音、成品音轨或配乐。

无线电另用 [alean 的呼救录音](https://freesound.org/people/alean/sounds/520327/) 和 [JovianSounds 的噪声](https://freesound.org/people/JovianSounds/sounds/524204/)。两条来源页均标为 CC0，工程仅含剪辑与滤波代码。

完整软件和美术的授权分界见 [LICENSE](LICENSE)。使用外部音轨、第三方名称或另加图样时，需要分别处理相应的权利。
