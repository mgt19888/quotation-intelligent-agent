#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报价单生成模块
"""

import os
import datetime
import openpyxl
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Font, Alignment, Border, Side
import requests
from io import BytesIO
import logging

logger = logging.getLogger(__name__)


class QuoteGenerator:
    def __init__(self, template_path='./报价表.xlsx'):
        """
        初始化报价生成器
        
        Args:
            template_path: Excel模板文件路径
        """
        self.template_path = template_path
        
    def generate_quote(self, customer_info, products, quote_info=None, company_info=None):
        """
        生成报价单
        
        Args:
            customer_info: 客户信息字典
            products: 产品列表
            quote_info: 报价单信息
            
        Returns:
            生成的文件路径
        """
        try:
            # 加载模板
            wb = openpyxl.load_workbook(self.template_path)
            ws = wb['报价单']
            
            # 填写报价单编号和日期
            quote_number = quote_info.get('quote_number', f"QT{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}")
            current_date = datetime.datetime.now().strftime('%Y年%m月%d日')
            
            # 根据Excel分析结果填写信息
            # 编号 (第4行) - 安全设置单元格值
            self._safe_set_cell_value(ws, 4, 2, quote_number)

            # 日期 (第4行第8列)
            self._safe_set_cell_value(ws, 4, 8, current_date)

            # 填写我们公司信息 (第6-10行，第2列) - 报价方信息
            if company_info:
                logger.info(f"填写公司信息: {company_info}")
                self._safe_set_cell_value(ws, 6, 2, company_info.get('company_name', ''))     # 公司名称
                self._safe_set_cell_value(ws, 7, 2, company_info.get('company_address', ''))  # 公司地址
                self._safe_set_cell_value(ws, 8, 2, company_info.get('contact_person', ''))   # 联系人
                self._safe_set_cell_value(ws, 9, 2, company_info.get('contact_phone', ''))    # 联系电话
                self._safe_set_cell_value(ws, 10, 2, company_info.get('contact_email', ''))   # 联系邮箱
                self._safe_set_cell_value(ws, 23, 2, company_info.get('quote_person', ''))

                # 客户信息 (第6-10行，第7列)
            logger.info(f"报价生成器接收到的客户信息: {customer_info}")

            company_name = customer_info.get('company_name', '')
            address = customer_info.get('address', '')
            contact_person = customer_info.get('contact_person', '')
            phone = customer_info.get('phone', '')
            email = customer_info.get('email', '')

            logger.info(f"准备填写客户信息: 公司={company_name}, 地址={address}, 联系人={contact_person}, 电话={phone}, 邮箱={email}")

            self._safe_set_cell_value(ws, 6, 7, company_name)     # 客户名称
            self._safe_set_cell_value(ws, 7, 7, address)          # 地址
            self._safe_set_cell_value(ws, 8, 7, contact_person)   # 联系人
            self._safe_set_cell_value(ws, 9, 7, phone)            # 联系方式
            self._safe_set_cell_value(ws, 10, 7, email)           # Email
            
            # 填写产品信息 (从第12行开始)
            start_row = 12
            for i, product in enumerate(products):
                row = start_row + i
                
                # 序号
                self._safe_set_cell_value(ws, row, 1, i + 1)

                # 产品名称型号
                self._safe_set_cell_value(ws, row, 2, product.get('product_name', ''))

                # 产品图片 (如果有图片URL)
                if product.get('image_url'):
                    try:
                        self._insert_product_image(ws, row, 3, product['image_url'])
                    except Exception as e:
                        logger.warning(f"插入产品图片失败: {e}")

                # 颜色
                self._safe_set_cell_value(ws, row, 6, product.get('color', ''))

                # 数量
                self._safe_set_cell_value(ws, row, 7, product.get('quantity', 1))

                # 单价
                price = product.get('price', product.get('price_tier1', ''))
                self._safe_set_cell_value(ws, row, 8, price)

            
            # 生成输出文件名
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            customer_name = customer_info.get('company_name', 'customer').replace(' ', '_')
            output_filename = f"报价单_{customer_name}_{timestamp}.xlsx"
            output_path = os.path.join('quotes', output_filename)
            
            # 确保输出目录存在
            os.makedirs('quotes', exist_ok=True)
            
            # 保存文件
            wb.save(output_path)
            
            logger.info(f"报价单生成成功: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"生成报价单失败: {e}")
            raise

    def _safe_set_cell_value(self, ws, row, col, value):
        """安全设置单元格值，处理合并单元格的情况"""
        try:
            cell = ws.cell(row=row, column=col)
            # 检查是否是合并单元格
            if hasattr(cell, 'coordinate'):
                for merged_range in ws.merged_cells.ranges:
                    if cell.coordinate in merged_range:
                        # 如果是合并单元格，设置左上角单元格的值
                        top_left = ws.cell(row=merged_range.min_row, column=merged_range.min_col)
                        top_left.value = value
                        return
            # 普通单元格直接设置值
            cell.value = value
        except Exception as e:
            logger.warning(f"设置单元格 ({row}, {col}) 值失败: {e}")

    def _insert_product_image(self, ws, row, col, image_url, max_width=100, max_height=80):
        """
        在Excel中插入产品图片
        
        Args:
            ws: 工作表对象
            row: 行号
            col: 列号
            image_url: 图片URL
            max_width: 最大宽度
            max_height: 最大高度
        """
        try:
            # 下载图片
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            
            # 创建图片对象
            img_data = BytesIO(response.content)
            img = ExcelImage(img_data)
            
            # 调整图片大小
            img.width = max_width
            img.height = max_height
            
            # 设置图片位置
            cell = ws.cell(row=row, column=col)
            img.anchor = cell.coordinate
            
            # 插入图片
            ws.add_image(img)
            
        except Exception as e:
            logger.warning(f"插入图片失败 {image_url}: {e}")
            # 如果图片插入失败，在单元格中写入图片URL
            ws.cell(row=row, column=col, value=f"图片: {image_url}")
    
    def get_quote_template_info(self):
        """
        获取报价单模板信息
        
        Returns:
            模板信息字典
        """
        try:
            wb = openpyxl.load_workbook(self.template_path)
            ws = wb['报价单']
            
            return {
                'template_name': '标准报价单模板',
                'max_products': 10,  # 可以根据实际模板调整
                'required_customer_fields': [
                    'company_name',
                    'address', 
                    'contact_person',
                    'phone',
                    'email'
                ],
                'required_product_fields': [
                    'product_name',
                    'quantity',
                    'price'
                ],
                'optional_product_fields': [
                    'color',
                    'image_url'
                ]
            }
        except Exception as e:
            logger.error(f"获取模板信息失败: {e}")
            return {}


def test_quote_generator():
    """测试报价生成功能"""
    generator = QuoteGenerator()
    
    # 测试数据
    customer_info = {
        'company_name': '测试科技有限公司',
        'address': '深圳市南山区科技园',
        'contact_person': '张先生',
        'phone': '13800138000',
        'email': 'test@example.com'
    }
    
    products = [
        {
            'product_name': 'Type-C数据线',
            'quantity': 100,
            'price': 15.5,
            'color': '黑色',
            'image_url': 'https://example.com/image1.jpg'
        },
        {
            'product_name': 'Lightning充电线',
            'quantity': 50,
            'price': 25.0,
            'color': '白色'
        }
    ]
    
    quote_info = {
        'quote_number': 'QT20250809001'
    }
    
    try:
        output_path = generator.generate_quote(customer_info, products, quote_info)
        print(f"测试报价单生成成功: {output_path}")
    except Exception as e:
        print(f"测试失败: {e}")


if __name__ == '__main__':
    test_quote_generator()
