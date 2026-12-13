# FigLab 2.0.3 部署与升级提示词

请在我的电脑上部署 FigLab 2.0.3。只从 https://github.com/dexiangli/figlab/releases/tag/FigLab2.0.3 获取新版，核对版本。不要使用旧安装压缩包，不要把旧 Git 历史、旧示例目录或本机研究数据推回仓库。

升级时先保存工作，通过 /api/locations 和 /api/project 记录旧版程序、数据和导出位置及课题、图件数量。已运行 2.0.3 就复用。旧版先备份并停止服务，解压新版到独立目录，不在旧克隆中拉取或覆盖。数据已分离时沿用原位置。若数据混在程序目录，先复制个人数据到独立数据根，包括 datasets、specs、figures.json、style_settings.json、overviews、history、outputs、exports 及其他个人工作文件，保留原目录用于回退。核对迁移前后数量，抽查旧图及工作表。

升级前备份个人数据和本机扩展，保留原数据根、样式和历史，不覆盖未提交改动。全新安装时使用独立的程序、Python 虚拟环境和个人数据目录，均放在桌面之外。新数据目录仅在初次初始化时从新版复制 datasets/fscv_demo、specs/fscv_demo.json、figures.json，保持对应目录结构，不覆盖已有文件。设置 FIGLAB_DATA_ROOT、FIGLAB_EXPORT_DIR，成品默认放数据根下 exports。推荐 Python 3.12，将 requirements.txt 安装到独立环境。Windows 设置 FIGLAB_PYTHON 为该环境的 python.exe，运行 Start-FigLab.cmd。其他系统用虚拟环境运行 python run.py 8778。仅监听本机，不另开日常端口。

Windows 有 D 盘时可用 D:/FigLab、D:/FigLabRuntime/python312、D:/FigLabData，成品按课题归档到 D:/FigLabData/exports。无 D 盘时选用户可写的独立目录。为当前用户持久设置上述路径变量并让本次启动生效。把新版根目录的 FigLab.url 复制到数据根和各课题的导出目录，命名为「打开 FigLab 制图台.url」，不覆盖其他目标，不在桌面建文件。此快捷方式仅用默认浏览器访问本机 8778，服务未运行时先用 Start-FigLab.cmd。

访问 http://127.0.0.1:8778/ 并核对 /api/locations、/api/project、/api/capabilities。使用者可以选择默认视觉风格或自定义。在独立测试目录用公开 FSCV 样例检查工作表、原始总览和恢复全部曲线。删除功能只能在临时合成数据上验收，禁止对实际课题试删。反馈版本、路径和验证结果。

以后我只提供数据和自然语言要求。你负责选择处理和绘图方法，不要求我填参数表。同批、同类型、同单位的原始曲线逐条标名，论文图单独制作。保留原始文件、工作表和历史，核验通过后交付。实验方法、个人配置和数据只留本机。
