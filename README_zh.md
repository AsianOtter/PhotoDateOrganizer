# 照片日期整理器

一个带有 Web 界面的 Python 工具，可从多种来源（EXIF、文件名、文件创建时间）推断照片的拍摄日期和时间。它使用标准化的日期前缀重命名文件，并可选择更新 EXIF 元数据。

## 功能特性

1.  **多源日期推断**：
    *   **EXIF 元数据**：使用 `DateTimeOriginal`、`DateTimeDigitized` 或通用的 `DateTime`。
    *   **文件名模式**：检测多种格式，如 `YYYYMMDD_HHMMSS`、`YYYY-MM-DD HH.MM.SS`、`Timestamp` 或简单的 `YYYYMMDD`。
    *   **文件属性**：回退到文件创建时间或修改时间。

2.  **非破坏性重命名**：
    *   在文件名前添加标准日期格式 `YYYY-MM-DD_HH-MM-SS`。
    *   如果文件名开头已存在符合标准格式的日期模式，则替换该模式。
    *   保留所有其他文件名信息（例如 `IMG_001.jpg` → `2023-01-01_12-00-00_IMG_001.jpg`）。

3.  **基于 Web 的图形界面**：
    *   **分类视图**：按推断日期的来源对文件进行分组（例如“EXIF: DateTimeOriginal”与“文件名: YYYYMMDD”）。
    *   **分页**：通过分页（每页 50 个文件）处理大量文件。
    *   **批量选择**：选择当前页面或整个类别中的所有文件。
    *   **预览与确认**：在应用任何更改前进行可视化确认。
    *   **实时预览**：点击原始文件名可在新标签页中查看图片。

4.  **EXIF 更新**：如果 EXIF 中缺少日期但可从其他来源推断，则添加 EXIF 元数据（由于库的限制，HEIC 文件除外）。

## 系统要求

- Python 3.6+
- `requirements.txt` 中列出的依赖包（`Pillow`、`piexif`、`tqdm`、`python-dateutil`、`Flask`）
- 现代网页浏览器（界面在本地运行）

## 安装

```bash
pip install -r requirements.txt
```

## 使用说明

### Web‑GUI 模式（推荐）

运行 Flask 服务器：

```bash
python3 app.py
```

服务器将在 `http://127.0.0.1:5000` 启动，并自动打开默认浏览器。

1.  **浏览**：在“目录”字段中输入包含照片的文件夹路径。可选项：指定要排除的目录。
2.  **扫描**：点击“扫描并分析”。工具将递归扫描目录并分析每张图片。
3.  **预览**：通过分类标签页导航。使用“上一页/下一页”在类别内翻页查看文件。
4.  **选择**：勾选要更新的文件。可使用“选择本页全部”/“取消选择本页”方便操作。
5.  **应用**：点击“应用所选更改”以执行重命名和 EXIF 更新。在写入磁盘前会显示确认对话框。

### CLI / 脚本调用

核心逻辑位于 `photo_organizer.py` 中。您可以导入 `PhotoOrganizer` 类以编程方式进行批量操作。

示例：

```python
from photo_organizer import PhotoOrganizer

organizer = PhotoOrganizer("/path/to/photos", dry_run=True)
files = organizer.scan_directory()
organizer.analyze_files(files)
# … 进一步处理
```

## 项目结构

```
.
├── app.py                    # Flask 网络服务器入口
├── exif_datetime.py          # EXIF 日期提取工具
├── photo_organizer.py        # 核心整理逻辑
├── requirements.txt          # Python 依赖包列表
├── templates/
│   └── index.html           # Web 界面 HTML/JavaScript 文件
└── README.md                # 英文说明文档
```

## 注意事项

- **HEIC 支持**：工具会重命名 HEIC 文件，但由于库的限制，**不会**更新其 EXIF 元数据。
- **备份**：在进行批量操作前，请务必备份您的照片。
- **性能**：扫描大型目录（超过 10,000 个文件）可能需要一两分钟。浏览器状态栏会显示进度。
- **安全性**：Web 服务器仅在本地运行（`127.0.0.1:5000`），不对外网暴露。

## 许可证

本项目基于 MIT 许可证提供。