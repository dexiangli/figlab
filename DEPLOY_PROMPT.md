# FigLab 2.0.1 部署提示词

请在我的电脑上部署 FigLab 2.0.1。只从 https://github.com/dexiangli/figlab/releases/tag/FigLab2.0.1 获取新版，核对版本。不要使用旧安装压缩包，不要把旧 Git 历史、旧示例目录或本机研究数据推回仓库。

先检查现有服务和数据位置，已运行 2.0.1 就复用。升级前备份个人数据和本机扩展，保留原数据根、样式和历史，不覆盖未提交改动。全新安装时使用独立的程序、Python 虚拟环境和个人数据目录，均放在桌面之外。新数据目录仅在初次初始化时从新版复制 datasets/fscv_demo、specs/fscv_demo.json、figures.json，保持对应目录结构，不覆盖已有文件。设置 FIGLAB_DATA_ROOT、FIGLAB_EXPORT_DIR，成品默认放数据根下 exports。推荐 Python 3.12，将 requirements.txt 安装到独立环境。Windows 设置 FIGLAB_PYTHON 为该环境的 python.exe，运行 Start-FigLab.cmd。其他系统用虚拟环境运行 python run.py 8778。仅监听本机，不另开日常端口。

访问 http://127.0.0.1:8778/ 并核对 /api/locations、/api/project、/api/capabilities。使用者可以选择默认视觉风格或自定义。用公开 FSCV 样例检查工作表、原始总览和恢复全部曲线。反馈版本、路径和验证结果。

以后我只提供数据和自然语言要求。你负责选择处理和绘图方法，不要求我填参数表。同批、同类型、同单位的原始曲线逐条标名，论文图单独制作。保留原始文件、工作表和历史，核验通过后交付。实验方法、个人配置和数据只留本机。
