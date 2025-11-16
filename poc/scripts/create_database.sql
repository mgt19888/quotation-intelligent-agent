-- 智能产品相似度分析系统数据库创建脚本
-- 请先创建数据库：CREATE DATABASE quotation_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE quotation_system;

-- 1. 产品信息表
CREATE TABLE IF NOT EXISTS products (
    id INT PRIMARY KEY AUTO_INCREMENT,
    image_name VARCHAR(255) NOT NULL UNIQUE COMMENT '图片文件名',
    image_url TEXT COMMENT '图片URL地址',
    
    -- 基本产品信息 (来自Excel)
    product_name VARCHAR(255) COMMENT '产品名称',
    main_type VARCHAR(100) COMMENT '主类型',
    sub_model VARCHAR(100) COMMENT '次型号',
    form_classification VARCHAR(255) COMMENT '形态分类',
    online_time VARCHAR(50) COMMENT '上线时间',
    attributes VARCHAR(50) COMMENT '属性',
    sales_status VARCHAR(50) COMMENT '销售状态',
    chip_config VARCHAR(255) COMMENT '芯片配置',
    product_params TEXT COMMENT '产品参数',
    
    -- 价格信息
    price_tier1 DECIMAL(10,2) COMMENT '一档(2PCS以下)',
    price_tier2 DECIMAL(10,2) COMMENT '二档(500PCS以内)',
    price_tier3 DECIMAL(10,2) COMMENT '三档(3000PCS以上)',
    
    -- 图片特征 (JSON格式)
    image_features JSON COMMENT '图片分析特征',
    
    -- 核心硬件特征 (用于快速过滤)
    main_color VARCHAR(50) COMMENT '主要颜色',
    input_interface VARCHAR(50) COMMENT '输入接口',
    output_interfaces JSON COMMENT '输出接口列表',
    cable_material VARCHAR(50) COMMENT '线缆材质',
    supports_fast_charging BOOLEAN DEFAULT FALSE COMMENT '支持快充',
    supports_audio BOOLEAN DEFAULT FALSE COMMENT '支持音频',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    -- 索引优化
    INDEX idx_main_type (main_type),
    INDEX idx_form_classification (form_classification),
    INDEX idx_chip_config (chip_config),
    INDEX idx_main_color (main_color),
    INDEX idx_input_interface (input_interface),
    INDEX idx_sales_status (sales_status),
    FULLTEXT idx_product_params (product_params)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='产品信息表';

-- 2. 搜索历史表
CREATE TABLE IF NOT EXISTS search_history (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id VARCHAR(100) COMMENT '用户ID',
    session_id VARCHAR(100) COMMENT '会话ID',
    
    search_type ENUM('image', 'text') NOT NULL COMMENT '搜索类型',
    search_query TEXT COMMENT '搜索查询内容',
    uploaded_image_url TEXT COMMENT '上传的图片URL',
    
    search_results JSON COMMENT '搜索结果',
    result_count INT DEFAULT 0 COMMENT '结果数量',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_search_type (search_type),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='搜索历史表';

-- 3. 用户公司信息表
CREATE TABLE IF NOT EXISTS company_info (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id VARCHAR(100) UNIQUE COMMENT '用户ID',
    
    company_name VARCHAR(255) NOT NULL COMMENT '公司名称',
    company_address TEXT COMMENT '公司地址',
    contact_person VARCHAR(100) COMMENT '联系人',
    contact_phone VARCHAR(50) COMMENT '联系电话',
    contact_email VARCHAR(100) COMMENT '联系邮箱',
    quote_person VARCHAR(100) COMMENT '报价人',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户公司信息表';

-- 4. 报价记录表
CREATE TABLE IF NOT EXISTS quote_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id VARCHAR(100) COMMENT '用户ID',
    
    -- 客户信息
    customer_name VARCHAR(255) COMMENT '客户名称',
    customer_address TEXT COMMENT '客户地址',
    customer_contact_person VARCHAR(100) COMMENT '客户联系人',
    customer_phone VARCHAR(50) COMMENT '客户电话',
    customer_email VARCHAR(100) COMMENT '客户邮箱',
    
    -- 报价产品信息 (JSON格式存储)
    quoted_products JSON COMMENT '报价产品列表，包含产品ID、数量、颜色、单价等',
    
    -- 报价文件信息
    quote_file_path VARCHAR(500) COMMENT '报价文件路径',
    quote_file_name VARCHAR(255) COMMENT '报价文件名',
    

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    
    INDEX idx_user_id (user_id),
    INDEX idx_customer_name (customer_name),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='报价记录表';

