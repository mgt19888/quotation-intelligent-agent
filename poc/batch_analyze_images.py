import os
import re
import csv
from openai import OpenAI
import pandas as pd

def read_image_names_from_md(md_file_path):
    """
    从markdown文件中读取图片名称
    """
    image_names = []
    try:
        with open(md_file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            
            # 使用正则表达式匹配表格中的图片名称（第一列）
            pattern = r'\|\s*([A-Z]+\d+\.png)\s*\|'
            matches = re.findall(pattern, content)
            
            # 去重并保持顺序
            seen = set()
            for match in matches:
                if match not in seen:
                    image_names.append(match)
                    seen.add(match)
                    
    except Exception as e:
        print(f"读取markdown文件时出错: {e}")
        
    return image_names

def construct_cos_url(image_name):
    """
    构造腾讯云COS图片地址
    """
    base_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2F"
    return base_url + image_name

def analyze_image_with_qwen(client, image_url, prompt):
    """
    使用阿里百练的qwen-vl-max模型分析图片
    """
    try:
        completion = client.chat.completions.create(
            model="qwen-vl-max",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                },
            ],
            stream=False,  # 改为非流式，简化处理
        )

        return completion.choices[0].message.content

    except Exception as e:
        print(f"分析图片时出错: {e}")
        return f"分析失败: {str(e)}"

def load_existing_results(csv_file_path):
    """
    加载已存在的分析结果
    """
    existing_results = []
    analyzed_images = set()
    
    if os.path.exists(csv_file_path):
        try:
            with open(csv_file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    existing_results.append({
                        'image_name': row['图片名称'],
                        'image_url': row['图片URL'],
                        'analysis': row['分析结果']
                    })
                    analyzed_images.add(row['图片名称'])
            print(f"📂 加载了 {len(existing_results)} 条已有分析结果")
        except Exception as e:
            print(f"❌ 加载现有结果时出错: {e}")
    else:
        print("📄 未找到现有分析结果文件，将创建新文件")
    
    return existing_results, analyzed_images

def append_results_to_table(new_results, existing_results, output_dir):
    """
    将新结果追加到现有表格中
    """
    # 合并所有结果
    all_results = existing_results + new_results
    
    # 文件路径
    md_file = os.path.join(output_dir, "图片分析结果表格.md")
    csv_file = os.path.join(output_dir, "图片分析结果表格.csv")
    txt_file = os.path.join(output_dir, "图片分析结果表格.txt")
    
    # 保存为Markdown表格
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write("# 产品图片分析结果\n\n")
        f.write("| 序号 | 图片名称 | 图片URL | 外观设计 | 接口类型 | 线缆设计 |\n")
        f.write("|------|----------|---------|----------|----------|----------|\n")
        
        for i, result in enumerate(all_results):
            # 简化分析结果显示
            analysis = result['analysis'].replace('\n', ' ').replace('|', '\\|')[:200] + "..."
            f.write(f"| {i+1} | {result['image_name']} | [查看图片]({result['image_url']}) | {analysis} | - | - |\n")
    
    # 保存为CSV文件
    with open(csv_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['序号', '图片名称', '图片URL', '分析结果'])
        
        for i, result in enumerate(all_results):
            writer.writerow([
                i+1,
                result['image_name'],
                result['image_url'],
                result['analysis']
            ])
    
    # 保存为TXT文件（便于阅读）
    with open(txt_file, 'w', encoding='utf-8') as f:
        f.write("产品图片分析结果\n")
        f.write("=" * 50 + "\n\n")
        
        for i, result in enumerate(all_results):
            f.write(f"【第{i+1}张图片】\n")
            f.write(f"图片名称: {result['image_name']}\n")
            f.write(f"图片地址: {result['image_url']}\n")
            f.write(f"分析结果:\n{result['analysis']}\n")
            f.write("-" * 50 + "\n\n")
    
    return md_file, csv_file, txt_file

def main():
    """
    主函数 - 增量分析模式
    """
    # 获取API密钥
    api_key = "sk-01f0ae598ab64988b67a124e21036831"
    if not api_key:
        print("🔑 请输入阿里百练API密钥（访问 https://bailian.console.aliyun.com/ 获取）：")
        api_key = input().strip()
        if not api_key:
            print("❌ 未提供API密钥，程序退出")
            return
    
    # 初始化OpenAI客户端
    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    
    # 设置文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    md_file_path = os.path.join(current_dir, "final_product_info.md")
    csv_file_path = os.path.join(current_dir, "图片分析结果表格.csv")
    
    # 加载已有的分析结果
    print("🔍 检查已有分析结果...")
    existing_results, analyzed_images = load_existing_results(csv_file_path)
    
    # 读取图片名称
    print("📋 正在读取产品信息表...")
    all_image_names = read_image_names_from_md(md_file_path)
    
    if not all_image_names:
        print("❌ 未找到图片名称")
        return
    
    # 筛选出未分析的图片
    unanalyzed_images = [img for img in all_image_names if img not in analyzed_images]
    
    print(f"📊 统计信息:")
    print(f"  • 总图片数量: {len(all_image_names)}")
    print(f"  • 已分析数量: {len(analyzed_images)}")
    print(f"  • 待分析数量: {len(unanalyzed_images)}")
    
    if not unanalyzed_images:
        print("✅ 所有图片都已分析完成！")
        return
    
    print(f"\n🆕 待分析的图片: {unanalyzed_images}")
    
    # 询问用户要分析多少张图片
    try:
        user_input = input(f"请输入要分析的图片数量 (最多{len(unanalyzed_images)}张，默认全部): ").strip()
        if user_input:
            num_images = int(user_input)
            num_images = min(num_images, len(unanalyzed_images))
        else:
            num_images = len(unanalyzed_images)
    except ValueError:
        num_images = len(unanalyzed_images)
    
    images_to_analyze = unanalyzed_images[:num_images]
    print(f"🎯 将分析 {len(images_to_analyze)} 张新图片: {images_to_analyze}")
    
    # 分析提示词
    prompt = """
请作为专业的数据线产品分析专家，对图片中的产品进行简洁准确的分析。
请严格按照以下JSON格式输出：

{
  "basic_info": {
    "product_category": "充电线|音频线|数据线|转接头|多功能线",
    "estimated_length": "短线|标准|长线"
  },
  "appearance": {
    "main_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "detail_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "has_brand_logo": true|false,
    "brand_name": "品牌名称或空字符串"
  },
  "interfaces": {
    "input_interface": "Type-C|Type-A|Micro-USB|Lightning|3.5mm音频|HDMI",
    "output_interfaces": ["接口类型列表"],
    "total_ports": 接口总数
  },
  "cable_properties": {
    "outer_material": "编织材质|塑料材质|金属材质|橡胶材质",
    "cable_structure": "一体式|分体式|转接头式"
  },
  "functions": {
    "supports_fast_charging": true|false,
    "supports_audio": true|false,
    "supports_data_transfer": true|false
  }
}

分析要求：
1. 重点关注接口类型、颜色、材质、功能特性
2. 所有字段必须填写，枚举值必须从给定选项选择
3. 基于图片实际内容进行客观分析
4. 保持输出简洁准确
"""
    
    # 分析新图片
    new_results = []
    for i, image_name in enumerate(images_to_analyze):
        print(f"\n🔄 正在分析第 {i+1}/{len(images_to_analyze)} 张图片: {image_name}")
        
        # 构造图片URL
        image_url = construct_cos_url(image_name)
        
        # 分析图片
        analysis = analyze_image_with_qwen(client, image_url, prompt)
        
        new_results.append({
            'image_name': image_name,
            'image_url': image_url,
            'analysis': analysis
        })
        
        print(f"✅ 完成分析: {image_name}")
    
    # 追加结果到现有表格
    print(f"\n💾 正在保存分析结果...")
    md_file, csv_file, txt_file = append_results_to_table(new_results, existing_results, current_dir)
    
    print(f"\n🎉 增量分析完成！")
    print(f"  • 新分析图片: {len(new_results)} 张")
    print(f"  • 总分析图片: {len(existing_results) + len(new_results)} 张")
    print(f"  📋 结果文件:")
    print(f"    - Markdown表格: {md_file}")
    print(f"    - CSV文件: {csv_file}")  
    print(f"    - 文本文件: {txt_file}")

if __name__ == "__main__":
    main() 