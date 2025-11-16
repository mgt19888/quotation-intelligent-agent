# 智能产品相似度分析系统 - 数据导入工具

## 📋 概述

这套工具用于将Excel产品目录和图片分析结果导入到MySQL数据库中，为智能产品相似度分析系统提供数据支持。

## 🗂️ 文件说明

- `create_database.sql` - 数据库表结构创建脚本
- `import_excel_data.py` - Excel产品数据导入脚本
- `import_image_analysis.py` - 图片分析结果导入脚本
- `run_import.py` - 一键执行所有导入步骤的主脚本

## 🚀 快速开始

### 1. 环境准备

确保已安装以下依赖：

```bash
pip install pandas mysql-connector-python openpyxl openai
```

### 2. 数据库准备

确保MySQL服务已启动，并且有相应的用户权限。

### 3. 配置修改

编辑 `run_import.py` 文件，修改数据库配置：

```python
db_config = {
    'host': 'localhost',        # 数据库主机
    'user': 'your_username',    # 数据库用户名
    'password': 'your_password', # 数据库密码
    'database': 'quotation_system', # 数据库名
    'charset': 'utf8mb4'
}
```

### 4. 一键导入

运行主脚本执行完整导入流程：

```bash
cd poc/scripts
python run_import.py
```

## 📊 导入流程

### 步骤1: 创建数据库和表
- 自动创建 `quotation_system` 数据库
- 创建所需的表结构（products, search_history, company_info, quote_records）
- 创建索引和视图

### 步骤2: 导入Excel数据
- 读取 `副本销售产品目录.xlsx` 文件
- 提取产品基本信息、价格等数据
- 插入到 `products` 表中

### 步骤3: 导入图片分析数据
- 读取 `图片分析结果表格.csv` 文件
- 使用AI或规则提取结构化特征
- 更新产品表的图片特征字段

### 步骤4: 验证导入结果
- 检查各表的记录数
- 验证数据完整性

## 🗄️ 数据库表结构

### products (产品信息表)
```sql
- id: 主键
- image_name: 图片文件名
- image_url: 图片URL
- product_name: 产品名称
- main_type: 主类型
- sub_model: 次型号
- form_classification: 形态分类
- chip_config: 芯片配置
- product_params: 产品参数
- price_tier1/2/3: 三档价格
- image_features: 图片特征(JSON)
- main_color: 主要颜色
- input_interface: 输入接口
- output_interfaces: 输出接口(JSON)
- supports_fast_charging: 支持快充
- supports_audio: 支持音频
```

### search_history (搜索历史表)
```sql
- id: 主键
- user_id: 用户ID
- search_type: 搜索类型(image/text)
- search_query: 搜索内容
- search_results: 搜索结果(JSON)
- result_count: 结果数量
```

### company_info (公司信息表)
```sql
- id: 主键
- user_id: 用户ID
- company_name: 公司名称
- company_address: 公司地址
- contact_person: 联系人
- contact_phone: 联系电话
- contact_email: 联系邮箱
- quote_person: 报价人
```

### quote_records (报价记录表)
```sql
- id: 主键
- user_id: 用户ID
- customer_name: 客户名称
- customer_address: 客户地址
- customer_contact_person: 客户联系人
- customer_phone: 客户电话
- customer_email: 客户邮箱
- quoted_products: 报价产品(JSON)
- quote_file_path: 报价文件路径
- status: 报价状态
```

## 🔧 单独运行脚本

如果需要单独运行某个脚本：

### 创建数据库表
```bash
mysql -u username -p < create_database.sql
```

### 导入Excel数据
```bash
python import_excel_data.py
```

### 导入图片分析数据
```bash
python import_image_analysis.py
```

## 📝 配置说明

### API密钥配置
在 `import_image_analysis.py` 中可以配置AI API密钥用于特征提取：

```python
api_key = "your_api_key_here"  # 阿里百炼API密钥
```

如果不配置API密钥，将使用规则方式提取特征。

### 文件路径配置
脚本会自动查找以下文件：
- `../副本销售产品目录.xlsx` - Excel产品目录
- `../图片分析结果表格.csv` - 图片分析结果

确保这些文件存在于正确的位置。

## ⚠️ 注意事项

1. **数据备份**: 导入前请备份现有数据
2. **权限检查**: 确保数据库用户有创建数据库和表的权限
3. **文件编码**: 确保CSV文件使用UTF-8编码
4. **内存使用**: 大量数据导入时注意内存使用情况
5. **网络连接**: 图片分析特征提取需要网络连接（如使用AI模式）

## 🐛 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查MySQL服务是否启动
   - 验证用户名密码是否正确
   - 确认网络连接

2. **文件不存在错误**
   - 检查Excel和CSV文件路径
   - 确认文件名是否正确

3. **编码错误**
   - 确保CSV文件使用UTF-8编码
   - 检查中文字符是否正常显示

4. **内存不足**
   - 分批处理大量数据
   - 增加系统内存或使用更小的批次

### 日志查看
脚本运行时会输出详细日志，包括：
- 处理进度
- 成功/失败统计
- 错误详情

## 📈 性能优化

1. **批量插入**: 脚本使用批量操作提高性能
2. **索引优化**: 自动创建必要的数据库索引
3. **事务管理**: 使用事务确保数据一致性
4. **内存管理**: 分批处理避免内存溢出

## 🔄 更新数据

如需更新已导入的数据：
1. 重新运行相应的导入脚本
2. 脚本会自动处理重复数据（使用 ON DUPLICATE KEY UPDATE）
3. 新数据会覆盖旧数据，保持最新状态

## 📞 技术支持

如遇到问题，请检查：
1. 日志输出中的错误信息
2. 数据库连接状态
3. 文件路径和权限
4. 依赖包是否正确安装
