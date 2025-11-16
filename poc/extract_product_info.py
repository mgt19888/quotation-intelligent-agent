import os
import pandas as pd
from openpyxl import load_workbook
from PIL import Image
import io
import re
import numpy as np
import hashlib
import json

def extract_images_and_info(excel_path, output_dir, json_output_path):
    """
    从Excel文件中提取图片和相关信息，并生成JSON文件
    
    参数:
    excel_path: Excel文件路径
    output_dir: 图片输出目录
    json_output_path: JSON文件输出路径
    """
    # 创建输出目录（如果不存在）
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # 使用pandas读取Excel数据，第一行作为表头
    df = pd.read_excel(excel_path, header=0)
    
    # 清理列名中的空格
    df.columns = df.columns.str.strip()
    
    # 使用openpyxl提取图片
    wb = load_workbook(excel_path)
    ws = wb.active
    
    # 存储提取的信息
    extracted_info = []
    
    # 获取图片和对应信息
    image_dict = {}  # 用于存储图片和对应的行索引
    image_content_dict = {}  # 用于存储图片内容的哈希值，防止重复保存相同的图片
    
    # 遍历工作表中的所有图片
    for image in ws._images:
        # 获取图片所在的单元格位置
        row = image.anchor._from.row + 1  # 行号（从1开始）
        col = image.anchor._from.col + 1  # 列号（从1开始）
        
        # 获取图片数据
        img_data = image._data()
        
        # 计算图片内容的哈希值
        img_hash = hashlib.md5(img_data).hexdigest()
        
        # 将行号和图片数据存储起来
        cell_key = f"{row}_{col}"
        image_dict[cell_key] = {
            'row': row,
            'col': col,
            'data': img_data,
            'hash': img_hash
        }
        
        # 记录图片哈希值对应的所有行
        if img_hash not in image_content_dict:
            image_content_dict[img_hash] = []
        image_content_dict[img_hash].append(row)
    
    # 图片哈希值到文件名的映射
    hash_to_filename = {}
    
    # 第一步：找出所有有图片的产品名称，并保存图片
    products_with_images = set()  # 存储有图片的产品名称
    
    for index, row in df.iterrows():
        # Excel行号是从1开始的，而DataFrame的索引是从0开始的
        excel_row = index + 2  # 加2是因为Excel有表头，而且从1开始计数
        
        # 检查这一行是否有图片
        row_has_image = False
        img_data = None
        img_hash = None
        
        # 查找与当前行关联的图片（图片位于第5列"外观（颜色）"）
        for cell_key, img_info in image_dict.items():
            if img_info['row'] == excel_row and img_info['col'] == 5:  # 第5列是外观（颜色）
                row_has_image = True
                img_data = img_info['data']
                img_hash = img_info['hash']
                break
        
        # 如果有图片且有产品名称
        if row_has_image and not pd.isna(row['名称']):
            product_code = str(row['名称']).strip()
            if product_code:
                products_with_images.add(product_code)
                
                # 如果这个图片内容已经有对应的文件名，使用已有的文件名
                if img_hash in hash_to_filename:
                    img_filename = hash_to_filename[img_hash]
                else:
                    # 图片文件名
                    img_filename = f"{product_code}.png"
                    hash_to_filename[img_hash] = img_filename
                    
                    # 保存图片
                    img_path = os.path.join(output_dir, img_filename)
                    if img_data and not os.path.exists(img_path):
                        try:
                            img = Image.open(io.BytesIO(img_data))
                            img.save(img_path)
                            print(f"保存图片: {img_path}")
                        except Exception as e:
                            print(f"保存图片 {img_path} 时出错: {e}")
    
    print(f"发现有图片的产品: {products_with_images}")
    
    # 第二步：提取所有相关产品行的信息（包括同一产品的多行数据）
    for index, row in df.iterrows():
        # 检查是否是有图片的产品
        if pd.isna(row['名称']):
            continue
            
        product_code = str(row['名称']).strip()
        if not product_code or product_code not in products_with_images:
            continue
        
        # 图片文件名就是产品名称
        img_filename = f"{product_code}.png"
        
        # 提取需要的信息
        info = {
            '图片名称': img_filename,
            '名称': str(row['名称']).strip() if not pd.isna(row['名称']) else '',
            '主类型': str(row['主类型']).strip() if not pd.isna(row['主类型']) else '',
            '次型号': str(row['次型号']).strip() if not pd.isna(row['次型号']) else '',
            '形态分类': str(row['形态分类']).strip() if not pd.isna(row['形态分类']) else '',
            '上线时间': str(row['上线时间']).strip() if not pd.isna(row['上线时间']) else '',
            '属性': str(row['属性']).strip() if not pd.isna(row['属性']) else '',
            '销售状态': str(row['销售状态']).strip() if not pd.isna(row['销售状态']) else '',
            '芯片配置': str(row['芯片配置']).strip() if not pd.isna(row['芯片配置']) else '',
            '产品参数': str(row['产品参数']).strip() if not pd.isna(row['产品参数']) else '',
            '一档(2PCS以下)': '',
            '二档(500PCS以内)': '',
            '三档(3000PCS以上)': ''
        }
        
        # 提取价格信息（从Excel列中获取）
        # 根据测试结果，这些价格信息可能在第27、28、29列
        try:
            # 使用iloc来访问具体列位置
            if len(row) > 26:  # 第27列（索引26）
                info['一档(2PCS以下)'] = str(row.iloc[26]) if not pd.isna(row.iloc[26]) else ''
            if len(row) > 27:  # 第28列（索引27）
                info['二档(500PCS以内)'] = str(row.iloc[27]) if not pd.isna(row.iloc[27]) else ''
            if len(row) > 28:  # 第29列（索引28）
                info['三档(3000PCS以上)'] = str(row.iloc[28]) if not pd.isna(row.iloc[28]) else ''
        except Exception as e:
            print(f"提取价格信息时出错: {e}")
        
        # 添加到提取的信息列表
        extracted_info.append(info)
    
    # 生成JSON文件
    with open(json_output_path, 'w', encoding='utf-8') as json_file:
        json.dump(extracted_info, json_file, ensure_ascii=False, indent=2)
    
    print(f"提取完成! 共提取了 {len(extracted_info)} 条产品信息。")
    print(f"JSON文件已保存到: {json_output_path}")

if __name__ == "__main__":
    # 设置路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    excel_path = os.path.join(parent_dir, "副本销售产品目录.xlsx")
    output_dir = os.path.join(current_dir, "product_images")
    json_output_path = os.path.join(current_dir, "final_product_info.json")
    
    # 执行提取
    extract_images_and_info(excel_path, output_dir, json_output_path) 