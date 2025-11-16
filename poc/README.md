# 产品目录图片提取工具

这个工具用于从Excel表格中提取产品图片和相关信息，并生成Markdown格式的产品信息表。

## 功能

1. 从Excel表格中提取图片
2. 以产品编号（如AA01、AA02）命名图片
3. 提取相关信息（主类型、次型号、形态分类、阿里价格）
4. 生成Markdown格式的产品信息表
5. 处理多行表格对应同一个图片的情况

## 使用方法

### 安装依赖

```bash
conda activate quotation
pip install -r requirements.txt
```

### 运行脚本

```bash
source venv/bin/activate & python extract_product_info.py
```

### 输出

1. 图片将保存在`product_images`目录中
2. 产品信息表将保存为`product_info.md`

## 注意事项

- Excel表格必须包含以下列：主类型、次型号、形态分类、阿里价格
- 图片将以第一列的产品编号命名
- 相同的图片只会保存一次，但在产品信息表中会显示所有关联的产品信息 



# 完整流程

source venv/bin/activate & python extract_product_info.py
source venv/bin/activate &  python batch_analyze_images.py

然后前端 启动 npm run dev

后端 python start_api.py 
