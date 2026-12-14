# FigLab 2.0.3 · 本地科研绘图平台

用于在本机处理科研数据、绘制单图并复制矢量图到 PPT。图件保留源数据和工作副本的关联。个人处理模板在本机维护。
Python 实现，前端为本地网页，五层之间以文件为契约，**不引入数据库、不联网、不需要 Node**。

## 开始使用

从 [FigLab 2.0.3](https://github.com/dexiangli/figlab/releases/tag/FigLab2.0.3) 下载源码并解压。使用 Python 3.10 以上版本，推荐 3.12。Windows 双击 Start-FigLab.cmd，首次安装依赖需要联网。macOS 和 Linux 在独立虚拟环境里运行 python -m pip install -r requirements.txt 和 python run.py 8778。浏览器打开 http://127.0.0.1:8778/ 。也可以交给本机 AI 执行[部署提示词](DEPLOY_PROMPT.md)。

**Windows 快捷方式** 服务运行时，双击根目录的 [FigLab.url](FigLab.url) 直接用默认浏览器打开本机制图台。可复制到各课题文件夹。它只打开网页，服务未启动时请先运行 Start-FigLab.cmd。

单线模式下「预览 PPT 版」和「复制 PPT 矢量图」仅显示选中曲线，常规导出仍按保存的配置生成。新版紧凑写入 points.json，在支持压缩的 Windows 文件系统上自动尝试压缩至少 1 MiB 的点位文件。历史和成品保留，空间仍会随数据增加。

首次选择风格后打开 [FSCV 公开示例及署名](datasets/fscv_demo/README.md)。点击「只看这条」临时预览，Esc 退出。「恢复全部曲线」显示所有曲线，不改变已排除的数据点。大图按需命中数据点，长工作表仅渲染可视窗口。

**删除课题或单图** 确认前核对图名、独占数据集和路径。确认后，FigLab 将清单内的工作文件、独占数据集（含内部原始快照）、相关记录及匹配的导出件送到系统回收站，不再把图移到其他课题，也不另存副本。共享数据、外部原件、自定义交付目录和无法匹配的文件保留。清空系统回收站才会释放占用。文件被占用时可能仅完成部分回收，请核对回收站并重新检查清单。系统还原文件不会自动恢复项目树条目。

**升级旧安装** 请重新下载，单独备份自己的数据和扩展。不要合并旧 Git 历史或从旧克隆推送。请停止转发旧安装包。新数据建议放到代码目录外，程序升级时保留数据根。不要上传自己的工作目录或含数据的 .figlab 项目。

## 青蓝风格与组图预览

在「绘图风格」中选择「青蓝 · 加粗闭合框」，新图使用 Arial 粗体、8.5 pt 轴标题和 7.5 pt 刻度。命令行也可指定 `--preset aqua`。已有图件保留原样。

项目管理器支持查看已导出的组图，下载 PDF、SVG、PNG 和图注，复制整图到 PPT，或打开来源单图。修改单图后需要重新导出组图。Windows 使用系统剪贴板，其他平台可使用支持 SVG 的浏览器或下载 SVG。

组图生成脚本将文件保存到数据根下的 `outputs/<组图ID>/`，文件名为 `plate.png`、`plate.svg`、`plate.pdf` 和 `plate.txt`。用不同于单图的 ID 登记，更新同一课题中的组图时沿用原 ID。例如，在已有课题及两张来源图的情况下调用

```python
from figlab import project

project.register_plate("folder_id", "comparison", "条件对比", ["figure_a", "figure_b"])
```

打开 `/?plate=comparison` 可直接预览。组图、图注和项目登记信息均保存在本机。

## 用自然语言绘图

把数据和要求交给你正在使用的 AI，例如「把同一批同类型的原始曲线放在一起，标出每个样品，再把指定的两组单独做成论文图」。模型负责解释实验和选择画法。FigLab 在本机保存工作表、单图和核验报告，不内置模型或上传数据。

Windows 在安装目录运行 FigLab.cmd --describe --json 查看版本、目录、课题、谱型和单图参数。Mac 和 Linux 用 python scripts/new_figure.py 替代 FigLab.cmd。示例先只读检查，再保存可编辑图。

    FigLab.cmd fscv_demo --fig example_a --folder "+示例" --dry-run --json
    FigLab.cmd fscv_demo --fig example_a --folder "+示例" --no-export --json

新数据支持文件、目录和 ZIP，指定 --kind 和 --id 谱型_YYYYMMDD。日期取实验日期。现有数据集从元数据识别类型。--folder 接受现有课题 ID 或名称，+名称 创建或复用。--options 接受单图 JSON 文件，如 {"style":{"line_width_pt":1.1}}。模型也可通过 Python 调用 figlab.creation.create_figure。需要新计算时由模型实现并验证，不能把不匹配的数据硬套到已有谱型。

默认执行完整导出。ok=false 时查看 problems、verify_failures 或 error。若规格已保存，在原图修正后重试。单图成品按课题写到数据根/exports，未归档的图按图名存放。显式配置 FIGLAB_EXPORT_DIR 可以更换目录。

**原始数据总览** 从当前单图打开，只读展示入库快照。可点任一缩略图单独查看、拖动放大横轴、悬停读取点序。不会应用后续工作表修改。仪器文件也可由本机助手在数据根的 overviews.json 登记独立分组，每组只使用一个来源目录和读取器。例如

    {"run_a":{"title":"批次 A · CV","folder":"f_default","dataset":"cv_20000105","reader":"chi_cv"}}

文件位于 datasets/<数据集>/raw/sources。chi_cv 读取带 Potential/V, Current/A 表头的 CHI CSV。yit10 仅适用已核对的 10 ms 计数格式（40 字节头、32 位小端计数、78 字节尾）。其他格式应先核实仪器定义。快照可能是处理过的数据，不等同于仪器文件。总览和论文单图分别保存与查看。

**多人使用** 每位使用者配置自己的 FIGLAB_DATA_ROOT，保存本人的处理规则、实验数据和 style_settings.json。首次可选默认单栏粗体风格、其他方案或自定义。不同用户不要并发写同一个数据根。Windows 可用 FIGLAB_PYTHON 指向独立环境的 python.exe，或在程序目录 python.local.txt 写入该路径。都未指定时启动器使用 .venv。基础 Python 仍须保留。
